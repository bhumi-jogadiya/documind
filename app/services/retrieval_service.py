from sqlalchemy import text
from sqlalchemy.orm import Session

SEARCH_SQL = text(
    """
    SELECT chunk_id, page_number, chunk_text,
           MATCH(chunk_text) AGAINST (:query IN NATURAL LANGUAGE MODE) AS score
    FROM document_chunks
    WHERE document_id = :document_id
      AND MATCH(chunk_text) AGAINST (:query IN NATURAL LANGUAGE MODE)
    ORDER BY score DESC
    LIMIT :limit
    """
)


def search_chunks(db: Session, document_id: int, query: str, limit: int = 5) -> list[dict]:
    """Return the chunks of one document that best match the query."""
    query = query.strip()
    if not query:
        return []

    rows = db.execute(
        SEARCH_SQL,
        {"query": query, "document_id": document_id, "limit": limit},
    ).mappings().all()

    return [dict(row) for row in rows]