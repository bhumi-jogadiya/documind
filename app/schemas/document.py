from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    document_id: int
    filename: str
    created_at: datetime | None = None


class DocumentDetail(DocumentResponse):
    extracted_text: str | None = None