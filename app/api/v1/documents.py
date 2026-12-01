
import logging

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    HTTPException,
    UploadFile,
    status,
    Query,
)

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.db.database import get_session

from app.models.document import Document, ProcessStatus

from app.schemas.document_schemas import (
    DocumentResponse,
    CheckStatus,
)

from app.schemas.document_list_schemas import (
    DocumentListItem,
    DocumentListResponse,
)

from app.schemas.question_schemas import (
    QuestionRequest,
    QuestionResponse,
    SourceResponse,
)

from app.services.document_services import (
    upload_document,
    check_doc_status,
)

from app.services.document_processing import process_document

from app.services.rag_graph import build_rag_graph

from app.services.groq_service import GroqServiceError

from app.utils.authicater import get_current_user


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/documents",
    tags=["Documents"],
)


def execute_question(
    question: str,
    owner_id: int,
    db: Session,
    document_id: int | None = None,
) -> QuestionResponse:

    graph = build_rag_graph(
        db=db,
        owner_id=owner_id,
        document_id=document_id,
    )

    result = graph.invoke({
        "question": question,
        "candidates": [],
        "chunks": [],
        "answer": "",
    })

    sources = []

    for index, chunk in enumerate(
        result["chunks"],
        start=1,
    ):

        sources.append(
            SourceResponse(
                source_id=f"S{index}",
                chunk_id=chunk["chunk_id"],
                document_id=chunk["document_id"],
                filename=chunk["filename"],
                page_number=chunk["page_number"],
                excerpt=chunk["content"][:500],
                relevance_score=chunk["rerank_score"],
            )
        )

    return QuestionResponse(
        scope=(
            "document"
            if document_id is not None
            else "all_documents"
        ),
        document_id=document_id,
        question=question,
        answer=result["answer"],
        sources=sources,
    )


@router.post(
    "",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_session),
    current_user: dict = Depends(get_current_user),
):

    try:

        document = await upload_document(
            file=file,
            owner_id=current_user["id"],
            db=db,
        )

        background_tasks.add_task(
            process_document,
            document.id,
        )

        return document

    except ValueError as exc:

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )

    finally:
        await file.close()


# --------------------------------------------------
# NEW ENDPOINT 1: List all documents belonging to user
# --------------------------------------------------

@router.get(
    "",
    response_model=DocumentListResponse,
)
def list_documents(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_session),
    current_user: dict = Depends(get_current_user),
):

    owner_id = current_user["id"]

    total = db.scalar(
        select(func.count())
        .select_from(Document)
        .where(Document.owner_id == owner_id)
    ) or 0

    statement = (
        select(Document)
        .where(Document.owner_id == owner_id)
        .order_by(
            Document.created_at.desc(),
            Document.id.desc(),
        )
        .limit(limit)
        .offset(offset)
    )

    documents = db.scalars(statement).all()

    return DocumentListResponse(
        total=total,
        limit=limit,
        offset=offset,
        items=[
            DocumentListItem.model_validate(document)
            for document in documents
        ],
    )


# --------------------------------------------------
# EXISTING ENDPOINT: Check document processing status
# --------------------------------------------------

@router.get("/status/{document_id}")
def check_status(
    document_id: int,
    db: Session = Depends(get_session),
    current_user: dict = Depends(get_current_user),
):

    try:

        return check_doc_status(
            document_id,
            current_user["id"],
            db,
        )

    except Exception:

        logger.exception("Document status check failed")

        raise HTTPException(
            status_code=503,
            detail="Unable to check document status",
        )


# --------------------------------------------------
# NEW ENDPOINT 2: Ask across ALL user's documents
# --------------------------------------------------

@router.post(
    "/ask",
    response_model=QuestionResponse,
)
def ask_all_documents(
    request: QuestionRequest,
    db: Session = Depends(get_session),
    current_user: dict = Depends(get_current_user),
):

    try:

        return execute_question(
            question=request.question,
            owner_id=current_user["id"],
            db=db,
            document_id=None,
        )

    except GroqServiceError:

        raise HTTPException(
            status_code=502,
            detail="Answer generation service is unavailable",
        )

    except Exception:

        logger.exception("Global document question failed")

        raise HTTPException(
            status_code=500,
            detail="Unable to process question",
        )


# --------------------------------------------------
# EXISTING RAG ENDPOINT: Ask about ONE document
# --------------------------------------------------

@router.post(
    "/{document_id}/ask",
    response_model=QuestionResponse,
)
def ask_document(
    document_id: int,
    request: QuestionRequest,
    db: Session = Depends(get_session),
    current_user: dict = Depends(get_current_user),
):

    document = db.scalar(
        select(Document).where(
            Document.id == document_id,
            Document.owner_id == current_user["id"],
        )
    )

    if document is None:

        raise HTTPException(
            status_code=404,
            detail="Document not found",
        )

    if document.status != ProcessStatus.COMPLETED:

        raise HTTPException(
            status_code=409,
            detail="Document processing is not completed",
        )

    try:

        return execute_question(
            question=request.question,
            owner_id=current_user["id"],
            db=db,
            document_id=document.id,
        )

    except GroqServiceError:

        raise HTTPException(
            status_code=502,
            detail="Answer generation service is unavailable",
        )

    except Exception:

        logger.exception("Document question failed")

        raise HTTPException(
            status_code=500,
            detail="Unable to process question",
        )
