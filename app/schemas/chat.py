from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    document_id: int
    question: str = Field(min_length=2, max_length=500)


class Source(BaseModel):
    page_number: int | None = None
    snippet: str


class AskResponse(BaseModel):
    answer: str
    sources: list[Source]