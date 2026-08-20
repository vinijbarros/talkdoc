from uuid import UUID

from pydantic import BaseModel, Field


class QuestionRequest(BaseModel):
    document_id: UUID
    question: str = Field(min_length=1)


class Reference(BaseModel):
    document_id: UUID
    chunk_id: UUID
    page_number: int = Field(ge=1)
    position: int = Field(ge=0)
    text: str
    score: float = Field(ge=0.0, le=1.0)


class AnswerResponse(BaseModel):
    document_id: UUID
    answer: str
    references: list[Reference] = Field(default_factory=list)


ChatRequest = QuestionRequest
ChatResponse = AnswerResponse
