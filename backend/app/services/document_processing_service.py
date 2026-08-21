import logging
from pathlib import Path
from uuid import UUID

from app.schemas.document import DocumentProcessingStatus
from app.services.chunking_service import create_document_chunks
from app.services.document_registry import DocumentRegistry
from app.services.embedding_service import (
    EmbeddingDimensionError,
    EmbeddingProviderError,
    EmbeddingService,
)
from app.services.pdf_service import PdfExtractionError, extract_pdf_pages
from app.services.vector_index_service import VectorIndex

logger = logging.getLogger(__name__)


def process_document_file(
    document_id: UUID,
    temp_file_path: str,
    document_registry: DocumentRegistry,
    embedding_service: EmbeddingService,
    vector_index: VectorIndex,
) -> None:
    path = Path(temp_file_path)
    document_registry.update_status(document_id, DocumentProcessingStatus.processing)

    try:
        contents = path.read_bytes()
        pages = extract_pdf_pages(contents)
        chunks = create_document_chunks(document_id, pages)
        embeddings = embedding_service.embed_texts([chunk.text for chunk in chunks])

        document_registry.set_chunks(document_id, chunks)
        vector_index.add_document(document_id, chunks, embeddings)
        document_registry.update_status(document_id, DocumentProcessingStatus.ready)
    except PdfExtractionError as exc:
        document_registry.update_status(
            document_id,
            DocumentProcessingStatus.failed,
            error_message=str(exc),
        )
    except (EmbeddingProviderError, EmbeddingDimensionError) as exc:
        logger.warning(
            "Document embedding failed",
            extra={"document_id": str(document_id), "error_type": type(exc).__name__},
        )
        document_registry.update_status(
            document_id,
            DocumentProcessingStatus.failed,
            error_message="Embedding provider unavailable. Try again later.",
        )
    except Exception:
        logger.exception("Unexpected document processing error")
        document_registry.update_status(
            document_id,
            DocumentProcessingStatus.failed,
            error_message="Document processing failed. Try again later.",
        )
    finally:
        try:
            path.unlink(missing_ok=True)
        except Exception:
            logger.warning("Could not remove temporary upload file", extra={"path": str(path)})
