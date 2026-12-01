
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class QuestionRequest(BaseModel):

    question: str = Field(
        min_length=1,
        max_length=4000,
    )

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str) -> str:

        value = value.strip()

        if not value:
            raise ValueError("Question cannot be empty")

        return value


class SourceResponse(BaseModel):

    source_id: str

    chunk_id: int
    document_id: int

    filename: str
    page_number: int | None

    excerpt: str

    relevance_score: float


class QuestionResponse(BaseModel):

    scope: Literal["document", "all_documents"]

    document_id: int | None = None

    question: str
    answer: str

    sources: list[SourceResponse]
