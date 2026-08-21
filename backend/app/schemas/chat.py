from uuid import UUID
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.core.config import settings


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1)


class QuestionRequest(BaseModel):
    question: str = Field(min_length=1, max_length=settings.max_question_chars)
    history: list[ChatMessage] = Field(default_factory=list)

    @field_validator("question")
    @classmethod
    def question_must_not_be_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Question cannot be blank.")
        return stripped


class Source(BaseModel):
    page: int = Field(ge=1)
    excerpt: str
    chunk_id: UUID
    score: float = Field(ge=-1.0, le=1.0)


class AnswerResponse(BaseModel):
    document_id: UUID
    answer: str
    sources: list[Source] = Field(default_factory=list)


Reference = Source
ChatRequest = QuestionRequest
ChatResponse = AnswerResponse
