from fastapi import APIRouter, File, UploadFile

from app.schemas.chat import ChatRequest, ChatResponse
from app.schemas.document import DocumentUploadResponse
from app.services.pdf_service import extract_pdf_text
from app.services.rag_service import answer_question

router = APIRouter()


@router.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/documents", response_model=DocumentUploadResponse)
async def upload_document(file: UploadFile = File(...)) -> DocumentUploadResponse:
    text = await extract_pdf_text(file)
    return DocumentUploadResponse(
        filename=file.filename or "document.pdf",
        characters=len(text),
        message="PDF recebido e texto extraido. Indexacao RAG ainda sera implementada.",
    )


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    answer = answer_question(request.question)
    return ChatResponse(answer=answer)
