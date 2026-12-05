from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.chat import ChatMessage, ChatSession
from app.models.user import User
from app.routers.documents import get_user_document
from app.schemas.chat import (
    AskRequest,
    AskResponse,
    MessageResponse,
    SessionCreate,
    SessionResponse,
    Source,
)
from app.services.gemini_service import generate_answer
from app.services.retrieval_service import search_chunks

router = APIRouter(prefix="/chat", tags=["Chat"])

NOT_FOUND_ANSWER = "I could not find this information in the document."
HISTORY_LIMIT = 6


def get_user_session(db: Session, session_id: int, user: User) -> ChatSession:
    """Fetch a chat session only if it belongs to this user."""
    session = (
        db.query(ChatSession)
        .filter(ChatSession.session_id == session_id, ChatSession.user_id == user.user_id)
        .first()
    )
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found",
        )
    return session


@router.post("/sessions", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
def create_session(
    body: SessionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # 404 if the document is not owned by this user
    get_user_document(db, body.document_id, current_user)

    session = ChatSession(document_id=body.document_id, user_id=current_user.user_id)
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


@router.get("/sessions", response_model=list[SessionResponse])
def list_sessions(
    document_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(ChatSession).filter(ChatSession.user_id == current_user.user_id)
    if document_id is not None:
        query = query.filter(ChatSession.document_id == document_id)
    return query.order_by(ChatSession.session_id.desc()).all()


@router.get("/sessions/{session_id}/messages", response_model=list[MessageResponse])
def get_messages(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = get_user_session(db, session_id, current_user)
    return (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session.session_id)
        .order_by(ChatMessage.message_id)
        .all()
    )


@router.post("/sessions/{session_id}/ask", response_model=AskResponse)
def ask_question(
    session_id: int,
    request: AskRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = get_user_session(db, session_id, current_user)

    # Last few messages, oldest first
    recent = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session.session_id)
        .order_by(ChatMessage.message_id.desc())
        .limit(HISTORY_LIMIT)
        .all()
    )
    history = [{"role": m.role, "message": m.message} for m in reversed(recent)]

    # Follow-up questions like "explain more" have no keywords of their own,
    # so we also search with the previous user question.
    previous_questions = [item["message"] for item in history if item["role"] == "user"]
    search_text = request.question
    if previous_questions:
        search_text = f"{previous_questions[-1]} {request.question}"

    chunks = search_chunks(db, session.document_id, search_text, limit=4)

    if chunks:
        answer = generate_answer(request.question, chunks, history)
        sources = [
            Source(page_number=chunk["page_number"], snippet=chunk["chunk_text"][:200])
            for chunk in chunks
        ]
    else:
        answer = NOT_FOUND_ANSWER
        sources = []

    db.add(ChatMessage(session_id=session.session_id, role="user", message=request.question))
    db.add(ChatMessage(session_id=session.session_id, role="assistant", message=answer))
    db.commit()

    return AskResponse(answer=answer, sources=sources)


@router.get("/sessions/{session_id}/export")
def export_session(
    session_id: int,
    file_format: str = Query(default="md", alias="format", pattern="^(md|txt)$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = get_user_session(db, session_id, current_user)
    document = get_user_document(db, session.document_id, current_user)
    messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session.session_id)
        .order_by(ChatMessage.message_id)
        .all()
    )

    if file_format == "md":
        lines = [f"# Chat notes: {document.filename}", ""]
        for m in messages:
            label = "You" if m.role == "user" else "DocuMind"
            lines += [f"**{label}:** {m.message}", ""]
        media_type = "text/markdown"
    else:
        lines = [f"Chat notes: {document.filename}", "=" * 40, ""]
        for m in messages:
            label = "You" if m.role == "user" else "DocuMind"
            lines += [f"{label}: {m.message}", ""]
        media_type = "text/plain"

    return Response(
        content="\n".join(lines),
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="documind_chat_{session_id}.{file_format}"'
        },
    )