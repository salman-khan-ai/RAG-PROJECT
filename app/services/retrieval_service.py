
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.chunk import Chunk
from app.models.document import Document, ProcessStatus
from app.services.embedding_service import generate_embeddings


def retrieve_candidate_chunks(
    question: str,
    owner_id: int,
    db: Session,
    candidate_k: int = 20,
    document_id: int | None = None,
) -> list[dict]:

    question = question.strip()

    if not question:
        raise ValueError("Question cannot be empty")

    if candidate_k < 1 or candidate_k > 100:
        raise ValueError("candidate_k must be between 1 and 100")

    query_embedding = generate_embeddings([question])[0]

    distance = Chunk.embedding.cosine_distance(
        query_embedding
    ).label("distance")

    statement = (
        select(
            Chunk.id.label("chunk_id"),
            Chunk.document_id,
            Chunk.chunk_index,
            Chunk.content,
            Chunk.page_number,
            Document.filename,
            distance,
        )
        .join(
            Document,
            Chunk.document_id == Document.id,
        )
        .where(
            Document.owner_id == owner_id,
            Document.status == ProcessStatus.COMPLETED,
            Chunk.embedding.is_not(None),
        )
    )

    # Restrict retrieval when asking about one document.
    if document_id is not None:
        statement = statement.where(
            Document.id == document_id
        )

    statement = (
        statement
        .order_by(distance.asc())
        .limit(candidate_k)
    )

    results = db.execute(statement).mappings().all()

    return [
        {
            "chunk_id": row["chunk_id"],
            "document_id": row["document_id"],
            "chunk_index": row["chunk_index"],
            "content": row["content"],
            "page_number": row["page_number"],
            "filename": row["filename"],
            "distance": float(row["distance"]),
        }
        for row in results
    ]
