
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile, HTTPException
from sqlalchemy.orm import Session

from app.models.document import Document, ProcessStatus


UPLOAD_DIR = Path("uploads")
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

ALLOWED_EXTENSIONS = {".pdf", ".txt"}


async def upload_document(
    file: UploadFile,
    owner_id: int,
    db: Session,
) -> Document:

    # 1. Validate filename and extension
    if not file.filename:
        raise ValueError("Filename is required")

    extension = Path(file.filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError("Only PDF and TXT files are allowed")

    # 2. Read the uploaded file with a size limit
    file_content = await file.read(MAX_FILE_SIZE + 1)

    if not file_content:
        raise ValueError("Uploaded file is empty")

    if len(file_content) > MAX_FILE_SIZE:
        raise ValueError("File exceeds the 10 MB limit")

    # 3. Validate actual file content
    if extension == ".pdf":
        if not file_content.startswith(b"%PDF-"):
            raise ValueError("Invalid PDF file")

        content_type = "application/pdf"

    else:
        try:
            file_content.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise ValueError("TXT file must contain valid UTF-8 text")

        content_type = "text/plain"

    # 4. Generate a unique physical filename
    unique_filename = f"{uuid4().hex}{extension}"

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    file_path = UPLOAD_DIR / unique_filename

    # 5. Save the physical file
    file_path.write_bytes(file_content)

    # 6. Create the database record
    document = Document(
        owner_id=owner_id,
        filename=file.filename,
        storage_path=str(file_path.resolve()),
        content_type=content_type,
        status=ProcessStatus.PENDING,
    )

    try:
        db.add(document)
        db.commit()
        db.refresh(document)

    except Exception:
        db.rollback()

        # Remove the physical file if database insertion fails
        file_path.unlink(missing_ok=True)

        raise

    return document

def check_doc_status(document_id:int, user_id:int, session: Session):
    document = session.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="document not found") 
    if document.owner_id != user_id:
         raise HTTPException(status_code=403 , detail="user not allowed")

    return document.status
     