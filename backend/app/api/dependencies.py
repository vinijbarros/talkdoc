from app.services.embedding_service import EmbeddingService, gemini_embedding_service
from app.services.generation_service import GenerationService, gemini_generation_service
from app.services.vector_index_service import VectorIndex, vector_index


def get_embedding_service() -> EmbeddingService:
    return gemini_embedding_service


def get_generation_service() -> GenerationService:
    return gemini_generation_service


def get_vector_index() -> VectorIndex:
    return vector_index
