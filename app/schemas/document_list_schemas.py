
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.document import ProcessStatus


class DocumentListItem(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    content_type: str
    status: ProcessStatus
    created_at: datetime


class DocumentListResponse(BaseModel):

    total: int
    limit: int
    offset: int

    items: list[DocumentListItem]
