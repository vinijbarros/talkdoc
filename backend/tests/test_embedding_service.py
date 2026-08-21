import math

import pytest

from app.services.embedding_service import (
    EmbeddingDimensionError,
    FakeEmbeddingService,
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
