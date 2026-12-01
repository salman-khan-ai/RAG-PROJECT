from pathlib import Path
from pypdf import PdfReader


def extract_document_text(
    storage_path: str,
    content_type: str,
) -> list[dict]:

    file_path = Path(storage_path)

    if not file_path.exists():
        raise FileNotFoundError("Document file not found")

    pages = []

    if content_type == "application/pdf":

        reader = PdfReader(str(file_path))

        for page_number, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""

            if text.strip():
                pages.append({
                    "page_number": page_number,
                    "text": text.strip(),
                })

    elif content_type == "text/plain":

        text = file_path.read_text(encoding="utf-8-sig")

        if text.strip():
            pages.append({
                "page_number": 1,
                "text": text.strip(),
            })

    else:
        raise ValueError("Unsupported document content type")

    if not pages:
        raise ValueError("No extractable text found in document")

    return pages