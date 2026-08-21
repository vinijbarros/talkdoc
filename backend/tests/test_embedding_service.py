import math

import pytest

from app.services.embedding_service import (
    EmbeddingDimensionError,
    EmbeddingProviderError,
    FakeEmbeddingService,
    GeminiEmbeddingService,
    normalize_embeddings,
    validate_embeddings,
)


def test_fake_embedding_service_is_deterministic_and_normalized() -> None:
    service = FakeEmbeddingService(dimensions=8)

    first = service.embed_texts(["contrato aluguel"])
    second = service.embed_texts(["contrato aluguel"])

    assert first == second
    assert math.isclose(sum(value * value for value in first[0]), 1.0, rel_tol=1e-6)


def test_validate_embeddings_rejects_inconsistent_dimensions() -> None:
    with pytest.raises(EmbeddingDimensionError):
        validate_embeddings([[1.0, 2.0], [1.0]], expected_count=2)


def test_validate_embeddings_rejects_wrong_count() -> None:
    with pytest.raises(EmbeddingDimensionError):
        validate_embeddings([[1.0]], expected_count=2)


def test_validate_embeddings_rejects_unexpected_dimensions() -> None:
    with pytest.raises(EmbeddingDimensionError):
        validate_embeddings([[1.0, 2.0, 3.0]], expected_count=1, expected_dimensions=2)


def test_normalize_embeddings_rejects_zero_vector() -> None:
    with pytest.raises(EmbeddingDimensionError):
        normalize_embeddings([[0.0, 0.0]])


def test_gemini_embedding_service_batches_requests_without_external_api() -> None:
    class Embedding:
        def __init__(self, values: list[float]) -> None:
            self.values = values

    class Result:
        def __init__(self, count: int) -> None:
            self.embeddings = [Embedding([1.0, 0.0]) for _ in range(count)]

    class Models:
        def __init__(self) -> None:
            self.batch_sizes: list[int] = []
            self.content_types: list[str] = []

        def embed_content(self, model, contents, config):
            self.batch_sizes.append(len(contents))
            self.content_types.extend(type(content).__name__ for content in contents)
            return Result(len(contents))

    class Client:
        def __init__(self) -> None:
            self.models = Models()

    service = GeminiEmbeddingService(model="fake-model", dimensions=2, batch_size=2)
    client = Client()
    service.client = client

    embeddings = service.embed_texts(["a", "b", "c", "d", "e"])

    assert len(embeddings) == 5
    assert client.models.batch_sizes == [2, 2, 1]
    assert client.models.content_types == ["Content"] * 5


def test_gemini_embedding_service_retries_one_by_one_when_batch_count_is_wrong() -> None:
    class Embedding:
        def __init__(self, values: list[float]) -> None:
            self.values = values

    class Result:
        def __init__(self, count: int) -> None:
            self.embeddings = [Embedding([1.0, 0.0]) for _ in range(count)]

    class Models:
        def __init__(self) -> None:
            self.batch_sizes: list[int] = []

        def embed_content(self, model, contents, config):
            self.batch_sizes.append(len(contents))
            if len(contents) > 1:
                return Result(1)
            return Result(1)

    class Client:
        def __init__(self) -> None:
            self.models = Models()

    service = GeminiEmbeddingService(model="fake-model", dimensions=2, batch_size=3)
    client = Client()
    service.client = client

    embeddings = service.embed_texts(["a", "b", "c"])

    assert len(embeddings) == 3
    assert client.models.batch_sizes == [3, 1, 1, 1]


def test_gemini_embedding_service_retries_retryable_provider_errors() -> None:
    class RetryableError(Exception):
        status_code = 429

    class Embedding:
        def __init__(self, values: list[float]) -> None:
            self.values = values

    class Result:
        embeddings = [Embedding([1.0, 0.0])]

    class Models:
        def __init__(self) -> None:
            self.calls = 0

        def embed_content(self, model, contents, config):
            self.calls += 1
            if self.calls == 1:
                raise RetryableError("429 Too Many Requests")
            return Result()

    class Client:
        def __init__(self) -> None:
            self.models = Models()

    service = GeminiEmbeddingService(
        model="fake-model",
        dimensions=2,
        batch_size=1,
        max_retries=1,
        retry_initial_delay_seconds=0,
    )
    client = Client()
    service.client = client

    embeddings = service.embed_texts(["a"])

    assert len(embeddings) == 1
    assert client.models.calls == 2


def test_gemini_embedding_service_does_not_retry_non_retryable_provider_errors() -> None:
    class NonRetryableError(Exception):
        status_code = 400

    class Models:
        def __init__(self) -> None:
            self.calls = 0

        def embed_content(self, model, contents, config):
            self.calls += 1
            raise NonRetryableError("400 Bad Request")

    class Client:
        def __init__(self) -> None:
            self.models = Models()

    service = GeminiEmbeddingService(
        model="fake-model",
        dimensions=2,
        batch_size=1,
        max_retries=3,
        retry_initial_delay_seconds=0,
    )
    client = Client()
    service.client = client

    with pytest.raises(EmbeddingProviderError):
        service.embed_texts(["a"])

    assert client.models.calls == 1
