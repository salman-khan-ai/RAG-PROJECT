
def build_context(
    chunks: list[dict],
    max_characters: int = 16000,
) -> str:

    if max_characters <= 0:
        raise ValueError("max_characters must be positive")

    context_parts = []
    total_characters = 0

    for index, chunk in enumerate(chunks, start=1):

        page = chunk["page_number"]

        page_reference = (
            f"Page: {page}"
            if page is not None
            else "Page: Unknown"
        )

        block_header = (
            f"[S{index}]\n"
            f"Document ID: {chunk['document_id']}\n"
            f"Filename: {chunk['filename']}\n"
            f"{page_reference}\n"
            "Content:\n"
        )

        remaining = max_characters - total_characters

        if remaining <= len(block_header):
            break

        content = chunk["content"]

        available_content = remaining - len(block_header)

        if len(content) > available_content:
            content = content[:available_content]

        block = block_header + content

        context_parts.append(block)
        total_characters += len(block)

        if total_characters >= max_characters:
            break

    return "\n\n---\n\n".join(context_parts)
