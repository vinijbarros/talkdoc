from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, Field


class DocumentProcessingStatus(StrEnum):
    pending = "pending"
    processing = "processing"
    ready = "ready"
    failed = "failed"


class DocumentStatus(BaseModel):
    id: UUID
    filename: str = Field(min_length=1)
    status: DocumentProcessingStatus
    created_at: datetime
    updated_at: datetime
    error_message: str | None = None


class DocumentChunk(BaseModel):
    document_id: UUID
    chunk_id: UUID
    page_number: int = Field(ge=1)
    text: str = Field(min_length=1)
    position: int = Field(ge=0)


class DocumentUploadResponse(BaseModel):
    document_id: UUID
    status: DocumentProcessingStatus
    message: str
