from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.api.dependencies import (
    get_embedding_service,
    get_generation_service,
    get_vector_index,
)
from app.schemas.chat import AnswerResponse, QuestionRequest
from app.schemas.document import (
    DocumentProcessingStatus,
    DocumentStatus,
    DocumentUploadResponse,
)
from app.services.chunking_service import create_document_chunks
from app.services.document_registry import document_registry
from app.services.embedding_service import (
    EmbeddingDimensionError,
    EmbeddingProviderError,
    EmbeddingService,
)
from app.services.generation_service import GenerationProviderError, GenerationService
from app.services.pdf_service import PdfExtractionError, extract_pdf_pages
from app.services.rag_service import (
    DocumentNotFoundError,
    DocumentNotReadyError,
    answer_question,
)
from app.services.upload_validation_service import (
    UploadValidationError,
    validate_pdf_upload,
)
from app.services.vector_index_service import VectorIndex

router = APIRouter()


@router.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/documents", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    embedding_service: EmbeddingService = Depends(get_embedding_service),
    vector_index: VectorIndex = Depends(get_vector_index),
) -> DocumentUploadResponse:
    contents = await file.read()

    try:
        validate_pdf_upload(file.filename, file.content_type, contents)
    except UploadValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    document = document_registry.create(file.filename or "document.pdf")
    document_registry.update_status(document.id, DocumentProcessingStatus.processing)

    try:
        pages = extract_pdf_pages(contents)
        chunks = create_document_chunks(document.id, pages)
        embeddings = embedding_service.embed_texts([chunk.text for chunk in chunks])
    except PdfExtractionError as exc:
        document_registry.update_status(
            document.id,
            DocumentProcessingStatus.failed,
            error_message=str(exc),
        )
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except (EmbeddingProviderError, EmbeddingDimensionError) as exc:
        safe_message = "Embedding provider unavailable. Try again later."
        document_registry.update_status(
            document.id,
            DocumentProcessingStatus.failed,
            error_message=safe_message,
        )
        raise HTTPException(status_code=503, detail=safe_message) from exc

    document_registry.set_chunks(document.id, chunks)
    vector_index.add_document(document.id, chunks, embeddings)
    document = document_registry.update_status(
        document.id,
        DocumentProcessingStatus.ready,
    )

    if document is None:
        raise HTTPException(status_code=500, detail="Document registry update failed.")

    return DocumentUploadResponse(
        document=document,
        chunks_count=len(chunks),
        message="PDF enviado e texto extraido com sucesso.",
    )


@router.get("/documents/{document_id}", response_model=DocumentStatus)
def get_document(document_id: UUID) -> DocumentStatus:
    document = document_registry.get(document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    return document


@router.post("/questions", response_model=AnswerResponse)
async def ask_question(
    request: QuestionRequest,
    embedding_service: EmbeddingService = Depends(get_embedding_service),
    generation_service: GenerationService = Depends(get_generation_service),
    vector_index: VectorIndex = Depends(get_vector_index),
) -> AnswerResponse:
    try:
        return answer_question(
            document_id=request.document_id,
            question=request.question,
            history=request.history,
            document_registry=document_registry,
            embedding_service=embedding_service,
            vector_index=vector_index,
            generation_service=generation_service,
        )
    except DocumentNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except DocumentNotReadyError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except (EmbeddingProviderError, EmbeddingDimensionError, GenerationProviderError) as exc:
        raise HTTPException(
            status_code=503,
            detail="AI provider unavailable. Try again later.",
        ) from exc
