from app.services.embedding_service import EmbeddingService, gemini_embedding_service
from app.services.vector_index_service import vector_index


def get_embedding_service() -> EmbeddingService:
    return gemini_embedding_service


def get_vector_index():
    return vector_index
