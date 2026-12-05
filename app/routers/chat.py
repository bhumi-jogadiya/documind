from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.routers.documents import get_user_document
from app.schemas.chat import AskRequest, AskResponse, Source
from app.services.gemini_service import generate_answer
from app.services.retrieval_service import search_chunks

router = APIRouter(prefix="/chat", tags=["Chat"])

NOT_FOUND_ANSWER = "I could not find this information in the document."


@router.post("/ask", response_model=AskResponse)
def ask_question(
    request: AskRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # 404 if this document does not belong to the logged-in user
    get_user_document(db, request.document_id, current_user)

    chunks = search_chunks(db, request.document_id, request.question, limit=4)
    if not chunks:
        return AskResponse(answer=NOT_FOUND_ANSWER, sources=[])

    answer = generate_answer(request.question, chunks)

    sources = [
        Source(page_number=chunk["page_number"], snippet=chunk["chunk_text"][:200])
        for chunk in chunks
    ]
    return AskResponse(answer=answer, sources=sources)