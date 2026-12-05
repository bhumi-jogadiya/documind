import os

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.document import Document, DocumentChunk
from app.models.user import User
from app.schemas.document import (
    ChunkResult,
    DocumentDetail,
    DocumentResponse,
    SummaryResponse,
)
from app.services.chunk_service import chunk_pages
from app.services.file_service import validate_and_save_file
from app.services.gemini_service import generate_summary
from app.services.retrieval_service import search_chunks
from app.services.text_service import extract_pages

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    original_name, saved_path = validate_and_save_file(file)

    try:
        pages = extract_pages(saved_path)
    except Exception:
        os.remove(saved_path)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Could not read this file",
        )

    if not pages:
        os.remove(saved_path)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No readable text found. Scanned PDFs are not supported yet",
        )

    document = Document(
        user_id=current_user.user_id,
        filename=original_name,
        file_path=saved_path,
        extracted_text="\n\n".join(page["text"] for page in pages),
    )
    db.add(document)
    db.flush()  # assigns document_id without finishing the transaction

    for chunk in chunk_pages(pages):
        db.add(
            DocumentChunk(
                document_id=document.document_id,
                chunk_text=chunk["text"],
                page_number=chunk["page_number"],
            )
        )

    db.commit()
    db.refresh(document)
    return document
def get_user_document(db: Session, document_id: int, user: User) -> Document:
    """Fetch a document only if it belongs to this user."""
    document = (
        db.query(Document)
        .filter(Document.document_id == document_id, Document.user_id == user.user_id)
        .first()
    )
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )
    return document


@router.get("", response_model=list[DocumentResponse])
def list_documents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(Document)
        .filter(Document.user_id == current_user.user_id)
        .order_by(Document.created_at.desc())
        .all()
    )


@router.get("/{document_id}", response_model=DocumentDetail)
def get_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_user_document(db, document_id, current_user)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    document = get_user_document(db, document_id, current_user)

    if os.path.exists(document.file_path):
        os.remove(document.file_path)

    db.delete(document)  # chunks and chat sessions are deleted automatically (cascade)
    db.commit()
@router.get("/{document_id}/search", response_model=list[ChunkResult])
def search_document(
    document_id: int,
    q: str = Query(min_length=2, max_length=200),
    limit: int = Query(default=5, ge=1, le=10),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Raises 404 if the document is not owned by this user
    get_user_document(db, document_id, current_user)
    return search_chunks(db, document_id, q, limit)

@router.post("/{document_id}/summary", response_model=SummaryResponse)
def summarize_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    document = get_user_document(db, document_id, current_user)

    if not document.extracted_text:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="This document has no text to summarize",
        )

    return SummaryResponse(summary=generate_summary(document.extracted_text))