from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class SessionCreate(BaseModel):
    document_id: int


class SessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    session_id: int
    document_id: int
    created_at: datetime | None = None


class MessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    message_id: int
    role: str
    message: str
    created_at: datetime | None = None


class AskRequest(BaseModel):
    question: str = Field(min_length=2, max_length=500)


class Source(BaseModel):
    page_number: int | None = None
    snippet: str


class AskResponse(BaseModel):
    answer: str
    sources: list[Source]