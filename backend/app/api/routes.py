from uuid import UUID

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.schemas.chat import AnswerResponse, QuestionRequest
from app.schemas.document import DocumentStatus, DocumentUploadResponse
from app.services.document_registry import document_registry
from app.services.rag_service import answer_question

router = APIRouter()


@router.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/documents", response_model=DocumentUploadResponse)
async def upload_document(file: UploadFile = File(...)) -> DocumentUploadResponse:
    document = document_registry.create(file.filename or "document.pdf")
    return DocumentUploadResponse(
        document=document,
        message="Documento registrado. Processamento RAG ainda sera implementado.",
    )


@router.get("/documents/{document_id}", response_model=DocumentStatus)
def get_document(document_id: UUID) -> DocumentStatus:
    document = document_registry.get(document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    return document


@router.post("/questions", response_model=AnswerResponse)
async def ask_question(request: QuestionRequest) -> AnswerResponse:
    if document_registry.get(request.document_id) is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    return answer_question(request.document_id, request.question)
