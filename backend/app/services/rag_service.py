from uuid import UUID

from app.core.config import settings
from app.schemas.chat import AnswerResponse, ChatMessage
from app.schemas.document import DocumentProcessingStatus
from app.services.document_registry import DocumentRegistry
from app.services.embedding_service import EmbeddingService
from app.services.generation_service import GenerationService
from app.services.prompt_service import RAG_SYSTEM_INSTRUCTION, build_rag_prompt, build_sources
from app.services.retrieval_service import retrieve_relevant_chunks
from app.services.vector_index_service import VectorIndex


class DocumentNotFoundError(ValueError):
    pass


class DocumentNotReadyError(ValueError):
    pass


def answer_question(
    document_id: UUID,
    question: str,
    history: list[ChatMessage],
    document_registry: DocumentRegistry,
    embedding_service: EmbeddingService,
    vector_index: VectorIndex,
    generation_service: GenerationService,
    top_k: int = settings.default_retrieval_top_k,
) -> AnswerResponse:
    document = document_registry.get(document_id)
    if document is None:
        raise DocumentNotFoundError("Document not found.")

    if document.status != DocumentProcessingStatus.ready:
        raise DocumentNotReadyError("Document is not ready for questions.")

    results = retrieve_relevant_chunks(
        document_id=document_id,
        question=question,
        embedding_service=embedding_service,
        vector_index=vector_index,
        top_k=top_k,
    )
    prompt = build_rag_prompt(question=question, history=history, results=results)
    answer = generation_service.generate_answer(prompt, RAG_SYSTEM_INSTRUCTION)

    return AnswerResponse(
        document_id=document_id,
        answer=answer,
        sources=build_sources(results),
    )
