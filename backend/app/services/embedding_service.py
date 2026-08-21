import hashlib
import logging
import time
from typing import Protocol

import numpy as np
from google import genai
from google.genai import types

from app.core.config import settings

logger = logging.getLogger(__name__)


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
        batch_size: int = settings.embedding_batch_size,
        max_retries: int = settings.embedding_max_retries,
        retry_initial_delay_seconds: float = settings.embedding_retry_initial_delay_seconds,
    ) -> None:
        self.model = model
        self.dimensions = dimensions
        self.batch_size = max(1, batch_size)
        self.max_retries = max(0, max_retries)
        self.retry_initial_delay_seconds = max(0.0, retry_initial_delay_seconds)
        self.client = genai.Client(api_key=settings.google_api_key)

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []

        if not settings.google_api_key:
            raise EmbeddingProviderError("Embedding provider is not configured.")

        embeddings: list[list[float]] = []
        for start in range(0, len(texts), self.batch_size):
            batch = texts[start : start + self.batch_size]
            batch_embeddings = self._request_embeddings(batch)
            try:
                embeddings.extend(
                    validate_embeddings(
                        batch_embeddings,
                        expected_count=len(batch),
                        expected_dimensions=self.dimensions,
                    )
                )
            except EmbeddingDimensionError:
                logger.warning(
                    "Embedding provider returned invalid dimensions",
                    extra={
                        "expected_dimensions": self.dimensions,
                        "returned_count": len(batch_embeddings),
                        "batch_size": len(batch),
                    },
                )
                if len(batch) == 1:
                    raise

                embeddings.extend(self._embed_texts_one_by_one(batch))

        return normalize_embeddings(
            validate_embeddings(
                embeddings,
                expected_count=len(texts),
                expected_dimensions=self.dimensions,
            )
        )

    def _embed_texts_one_by_one(self, texts: list[str]) -> list[list[float]]:
        embeddings: list[list[float]] = []

        for text in texts:
            single_embedding = self._request_embeddings([text])
            embeddings.extend(
                validate_embeddings(
                    single_embedding,
                    expected_count=1,
                    expected_dimensions=self.dimensions,
                )
            )

        return embeddings

    def _request_embeddings(self, texts: list[str]) -> list[list[float]]:
        for attempt in range(self.max_retries + 1):
            try:
                result = self.client.models.embed_content(
                    model=self.model,
                    contents=[_to_content(text) for text in texts],
                    config=types.EmbedContentConfig(
                        output_dimensionality=self.dimensions
                    ),
                )
                return [embedding.values for embedding in result.embeddings]
            except Exception as exc:
                status_code = _get_status_code(exc)
                if attempt < self.max_retries and _is_retryable_provider_error(exc):
                    delay = self.retry_initial_delay_seconds * (2**attempt)
                    logger.warning(
                        "Embedding provider request will be retried",
                        extra={
                            "error_type": type(exc).__name__,
                            "status_code": status_code,
                            "batch_size": len(texts),
                            "attempt": attempt + 1,
                            "delay_seconds": delay,
                        },
                    )
                    if delay > 0:
                        time.sleep(delay)
                    continue

                logger.warning(
                    "Embedding provider request failed",
                    extra={
                        "error_type": type(exc).__name__,
                        "status_code": status_code,
                        "batch_size": len(texts),
                    },
                )
                raise EmbeddingProviderError("Embedding provider unavailable.") from exc

        raise EmbeddingProviderError("Embedding provider unavailable.")


class FakeEmbeddingService:
    def __init__(self, dimensions: int = 16) -> None:
        self.dimensions = dimensions

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        embeddings = [self._embed_text(text) for text in texts]
        return normalize_embeddings(
            validate_embeddings(
                embeddings,
                expected_count=len(texts),
                expected_dimensions=self.dimensions,
            )
        )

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
    expected_dimensions: int | None = None,
) -> list[list[float]]:
    if len(embeddings) != expected_count:
        raise EmbeddingDimensionError("Embedding count does not match input count.")

    if not embeddings:
        return embeddings

    actual_dimensions = len(embeddings[0])
    if actual_dimensions == 0:
        raise EmbeddingDimensionError("Embedding vector cannot be empty.")

    for embedding in embeddings:
        if len(embedding) != actual_dimensions:
            raise EmbeddingDimensionError("Embedding dimensions are inconsistent.")

    if expected_dimensions is not None and actual_dimensions != expected_dimensions:
        raise EmbeddingDimensionError("Embedding dimensions do not match configuration.")

    return embeddings


def _to_content(text: str) -> types.Content:
    return types.Content(parts=[types.Part.from_text(text=text)])


def _get_status_code(exc: Exception) -> int | None:
    status_code = getattr(exc, "status_code", None)
    return status_code if isinstance(status_code, int) else None


def _is_retryable_provider_error(exc: Exception) -> bool:
    status_code = _get_status_code(exc)
    if status_code in {429, 500, 502, 503, 504}:
        return True

    message = str(exc)
    return any(code in message for code in ("429", "500", "502", "503", "504"))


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
