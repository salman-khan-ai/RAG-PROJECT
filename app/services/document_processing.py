from sqlalchemy import delete

from app.db.database import SessionLocal
from app.models.document import Document, ProcessStatus
from app.models.chunk import Chunk

from app.services.document_extracter import extract_document_text
from app.services.text_chunker import create_chunks
from app.services.embedding_service import generate_embeddings


def process_document(document_id: int):

    with SessionLocal() as session:

        document = session.get(Document, document_id)

        if document is None:
            return

        try:
            # Step 1: Mark document as processing
            document.status = ProcessStatus.PROCESSING
            session.commit()

            # Step 2: Extract text
            pages = extract_document_text(
                storage_path=document.storage_path,
                content_type=document.content_type,
            )

            # Step 3: Split text into chunks
            chunks = create_chunks(pages)

            # Step 4: Generate embeddings
            texts = [chunk["content"] for chunk in chunks]

            embeddings = generate_embeddings(texts)

            # Step 5: Save chunks and embeddings
            chunk_records = []

            for chunk, embedding in zip(chunks, embeddings):

                chunk_record = Chunk(
                    document_id=document.id,
                    chunk_index=chunk["chunk_index"],
                    content=chunk["content"],
                    embedding=embedding,
                    page_number=chunk["page_number"],
                )

                chunk_records.append(chunk_record)

            # Replace any previous chunks if processing is retried.
            session.execute(
                delete(Chunk).where(
                    Chunk.document_id == document.id
                )
            )

            session.add_all(chunk_records)

            # Step 6: Mark document as completed
            document.status = ProcessStatus.COMPLETED

            # Chunks and COMPLETED status commit together.
            session.commit()

        except Exception:
            session.rollback()

            try:
                document = session.get(Document, document_id)

                if document is not None:
                    document.status = ProcessStatus.FAILED
                    session.commit()

            except Exception:
                session.rollback()

            raise