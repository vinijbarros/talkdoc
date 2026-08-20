from uuid import UUID

from app.core.config import settings
from app.schemas.chat import AnswerResponse, Reference
from app.services.embedding_service import EmbeddingService
from app.services.vector_index_service import VectorIndex


def answer_question(
    document_id: UUID,
    question: str,
    embedding_service: EmbeddingService,
    vector_index: VectorIndex,
    top_k: int = settings.default_retrieval_top_k,
) -> AnswerResponse:
    query_embedding = embedding_service.embed_texts([question])[0]
    search_results = vector_index.search(document_id, query_embedding, top_k)
    references = [
        Reference(
            document_id=result.chunk.document_id,
            chunk_id=result.chunk.chunk_id,
            page_number=result.chunk.page_number,
            position=result.chunk.position,
            text=result.chunk.text,
            score=result.score,
        )
        for result in search_results
    ]

    return AnswerResponse(
        document_id=document_id,
        answer=(
            "RAG generativo ainda nao implementado. "
            "Trechos relevantes foram recuperados para a pergunta."
        ),
        references=references,
    )
