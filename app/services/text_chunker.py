def split_text(
    text: str,
    chunk_size: int = 1000,
    overlap: int = 150,
) -> list[str]:

    if chunk_size <= 0:
        raise ValueError("Chunk size must be positive")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("Overlap must be smaller than chunk size")

    chunks = []
    start = 0
    text_length = len(text)

    while start < text_length:

        end = min(start + chunk_size, text_length)

        if end < text_length:
            split_position = text.rfind(" ", start + chunk_size // 2, end)

            if split_position > start:
                end = split_position

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= text_length:
            break

        start = end - overlap

    return chunks


def create_chunks(pages: list[dict]) -> list[dict]:

    all_chunks = []
    chunk_index = 0

    for page in pages:

        page_chunks = split_text(page["text"])

        for content in page_chunks:
            all_chunks.append({
                "chunk_index": chunk_index,
                "content": content,
                "page_number": page["page_number"],
            })

            chunk_index += 1

    if not all_chunks:
        raise ValueError("No chunks generated from document")

    return all_chunks