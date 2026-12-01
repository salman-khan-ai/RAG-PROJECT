
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.document import ProcessStatus


class DocumentResponse(BaseModel):
    id: int
    filename: str
    content_type: str
    status: ProcessStatus
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class CheckStatus(BaseModel):
    id : int

