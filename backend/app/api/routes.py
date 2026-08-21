from pathlib import PurePath
from tempfile import NamedTemporaryFile
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile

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
from app.core.config import settings
from app.services.document_registry import document_registry
from app.services.document_processing_service import process_document_file
from app.services.embedding_service import (
    EmbeddingDimensionError,
    EmbeddingProviderError,
    EmbeddingService,
)
from app.services.generation_service import GenerationProviderError, GenerationService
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


@router.post("/documents", response_model=DocumentUploadResponse, status_code=202)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    embedding_service: EmbeddingService = Depends(get_embedding_service),
    vector_index: VectorIndex = Depends(get_vector_index),
) -> DocumentUploadResponse:
    contents = await file.read()

    try:
        validate_pdf_upload(file.filename, file.content_type, contents)
    except UploadValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    safe_filename = PurePath(file.filename or "document.pdf").name or "document.pdf"
    document = document_registry.create(safe_filename)

    with NamedTemporaryFile(delete=False, prefix="talkdoc-", suffix=".pdf") as temp_file:
        temp_file.write(contents)
        temp_file_path = temp_file.name

    background_tasks.add_task(
        process_document_file,
        document.id,
        temp_file_path,
        document_registry,
        embedding_service,
        vector_index,
    )

    return DocumentUploadResponse(
        document_id=document.id,
        status=document.status,
        message="Documento recebido. Processamento iniciado em background.",
    )


@router.get("/documents/{document_id}/status", response_model=DocumentStatus)
def get_document_status(document_id: UUID) -> DocumentStatus:
    document = document_registry.get(document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    return document


@router.post("/documents/{document_id}/questions", response_model=AnswerResponse)
async def ask_question(
    document_id: UUID,
    request: QuestionRequest,
    embedding_service: EmbeddingService = Depends(get_embedding_service),
    generation_service: GenerationService = Depends(get_generation_service),
    vector_index: VectorIndex = Depends(get_vector_index),
) -> AnswerResponse:
    if len(request.question) > settings.max_question_chars:
        raise HTTPException(status_code=422, detail="Question is too long.")

    try:
        return answer_question(
            document_id=document_id,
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
