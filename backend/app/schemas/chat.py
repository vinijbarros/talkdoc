from uuid import UUID

from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: str = Field(pattern="^(user|assistant)$")
    content: str = Field(min_length=1)


class QuestionRequest(BaseModel):
    document_id: UUID
    question: str = Field(min_length=1)
    history: list[ChatMessage] = Field(default_factory=list)


class Source(BaseModel):
    page: int = Field(ge=1)
    excerpt: str
    chunk_id: UUID
    score: float = Field(ge=0.0, le=1.0)


class AnswerResponse(BaseModel):
    document_id: UUID
    answer: str
    sources: list[Source] = Field(default_factory=list)


Reference = Source
ChatRequest = QuestionRequest
ChatResponse = AnswerResponse
