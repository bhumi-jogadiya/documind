from pathlib import Path

from pypdf import PdfReader


def clean_text(text: str) -> str:
    return text.replace("\x00", "").strip()


def extract_pages(file_path: str) -> list[dict]:
    """Extract text page by page.

    Returns a list like [{"page_number": 1, "text": "..."}, ...].
    Pages with no text are skipped.
    """
    path = Path(file_path)

    if path.suffix.lower() == ".pdf":
        reader = PdfReader(file_path)
        pages = []
        for number, page in enumerate(reader.pages, start=1):
            text = clean_text(page.extract_text() or "")
            if text:
                pages.append({"page_number": number, "text": text})
        return pages

    # A TXT file counts as one single page
    text = clean_text(path.read_text(encoding="utf-8", errors="ignore"))
    return [{"page_number": 1, "text": text}] if text else []