import hashlib
from typing import Protocol

import numpy as np
from google import genai
from google.genai import types

from app.core.config import settings


class EmbeddingProviderError(RuntimeError):
    pass


class EmbeddingDimensionError(ValueError):
    pass


class EmbeddingService(Protocol):
    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        pass


class GeminiEmbeddingService:
    def __init__(
        self,
        model: str = settings.gemini_embedding_model,
        dimensions: int = settings.embedding_dimensions,
    ) -> None:
        self.model = model
        self.dimensions = dimensions
        self.client = genai.Client(api_key=settings.google_api_key)

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []

        try:
            result = self.client.models.embed_content(
                model=self.model,
                contents=texts,
                config=types.EmbedContentConfig(
                    output_dimensionality=self.dimensions
                ),
            )
        except Exception as exc:
            raise EmbeddingProviderError("Embedding provider unavailable.") from exc

        embeddings = [embedding.values for embedding in result.embeddings]
        return normalize_embeddings(validate_embeddings(embeddings, len(texts)))


class FakeEmbeddingService:
    def __init__(self, dimensions: int = 16) -> None:
        self.dimensions = dimensions

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        embeddings = [self._embed_text(text) for text in texts]
        return normalize_embeddings(validate_embeddings(embeddings, len(texts)))

    def _embed_text(self, text: str) -> list[float]:
        vector = np.zeros(self.dimensions, dtype=np.float32)
        for token in text.lower().split():
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % self.dimensions
            vector[index] += 1.0
        return vector.tolist()


def validate_embeddings(
    embeddings: list[list[float]],
    expected_count: int,
) -> list[list[float]]:
    if len(embeddings) != expected_count:
        raise EmbeddingDimensionError("Embedding count does not match input count.")

    if not embeddings:
        return embeddings

    expected_dimensions = len(embeddings[0])
    if expected_dimensions == 0:
        raise EmbeddingDimensionError("Embedding vector cannot be empty.")

    for embedding in embeddings:
        if len(embedding) != expected_dimensions:
            raise EmbeddingDimensionError("Embedding dimensions are inconsistent.")

    return embeddings


def normalize_embeddings(embeddings: list[list[float]]) -> list[list[float]]:
    normalized: list[list[float]] = []

    for embedding in embeddings:
        vector = np.asarray(embedding, dtype=np.float32)
        norm = np.linalg.norm(vector)
        if norm == 0:
            raise EmbeddingDimensionError("Embedding vector cannot have zero norm.")
        normalized.append((vector / norm).tolist())

    return normalized


gemini_embedding_service = GeminiEmbeddingService()
