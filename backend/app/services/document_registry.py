from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.schemas.document import DocumentProcessingStatus, DocumentStatus


class DocumentRegistry:
    def __init__(self) -> None:
        self._documents: dict[UUID, DocumentStatus] = {}

    def create(self, filename: str) -> DocumentStatus:
        now = datetime.now(UTC)
        document = DocumentStatus(
            id=uuid4(),
            filename=filename,
            status=DocumentProcessingStatus.pending,
            created_at=now,
            updated_at=now,
        )
        self._documents[document.id] = document
        return document

    def get(self, document_id: UUID) -> DocumentStatus | None:
        return self._documents.get(document_id)

    def update_status(
        self,
        document_id: UUID,
        status: DocumentProcessingStatus,
        error_message: str | None = None,
    ) -> DocumentStatus | None:
        document = self._documents.get(document_id)
        if document is None:
            return None

        updated = document.model_copy(
            update={
                "status": status,
                "updated_at": datetime.now(UTC),
                "error_message": error_message,
            }
        )
        self._documents[document_id] = updated
        return updated


document_registry = DocumentRegistry()
