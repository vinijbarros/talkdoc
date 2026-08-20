from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel


class DocumentProcessingStatus(StrEnum):
    pending = "pending"
    processing = "processing"
    ready = "ready"
    failed = "failed"


class DocumentStatus(BaseModel):
    id: UUID
    filename: str
    status: DocumentProcessingStatus
    created_at: datetime
    updated_at: datetime
    error_message: str | None = None


class DocumentUploadResponse(BaseModel):
    document: DocumentStatus
    message: str
