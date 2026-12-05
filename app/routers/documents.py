import os

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.document import Document, DocumentChunk
from app.models.user import User
from app.schemas.document import DocumentResponse
from app.services.file_service import validate_and_save_file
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

    for page in pages:
        db.add(
            DocumentChunk(
                document_id=document.document_id,
                chunk_text=page["text"],
                page_number=page["page_number"],
            )
        )

    db.commit()
    db.refresh(document)
    return document