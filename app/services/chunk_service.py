def split_text(text: str, chunk_size: int = 800, overlap: int = 100) -> list[str]:
    """Split text into overlapping chunks, breaking at word boundaries."""
    if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("chunk_size must be positive and larger than overlap")

    # Collapse newlines and repeated spaces into single spaces
    text = " ".join(text.split())
    if not text:
        return []

    chunks = []
    start = 0
    length = len(text)

    while start < length:
        end = min(start + chunk_size, length)

        # If we are cutting in the middle of the text, move the cut back to a space
        if end < length:
            cut = text.rfind(" ", start + chunk_size // 2, end)
            if cut != -1:
                end = cut

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

        if end >= length:
            break

        # Next chunk starts `overlap` characters back, moved forward to a word start
        next_start = end - overlap
        space = text.find(" ", next_start, end)
        if space != -1:
            next_start = space + 1
        start = max(next_start, start + 1)

    return chunks


def chunk_pages(pages: list[dict], chunk_size: int = 800, overlap: int = 100) -> list[dict]:
    """Turn [{"page_number", "text"}] into smaller chunks that keep their page number."""
    chunks = []
    for page in pages:
        for piece in split_text(page["text"], chunk_size, overlap):
            chunks.append({"page_number": page["page_number"], "text": piece})
    return chunks