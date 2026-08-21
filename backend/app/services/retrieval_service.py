from uuid import UUID

from app.core.config import settings
from app.services.embedding_service import EmbeddingService
from app.services.vector_index_service import SearchResult, VectorIndex


def retrieve_relevant_chunks(
    document_id: UUID,
    question: str,
    embedding_service: EmbeddingService,
    vector_index: VectorIndex,
    top_k: int = settings.default_retrieval_top_k,
) -> list[SearchResult]:
    query_embedding = embedding_service.embed_texts([question])[0]
    return vector_index.search(document_id, query_embedding, top_k)
