import fitz
from fastapi.testclient import TestClient
import pytest

from app.api.dependencies import get_embedding_service, get_generation_service, get_vector_index
from app.main import app
from app.services.embedding_service import (
    EmbeddingProviderError,
    EmbeddingService,
    FakeEmbeddingService,
)
from app.services.generation_service import FakeGenerationService, GenerationService
from app.services.vector_index_service import VectorIndex


def make_client(
    embedding_service: EmbeddingService | None = None,
    vector_index: VectorIndex | None = None,
    generation_service: GenerationService | None = None,
) -> TestClient:
    app.dependency_overrides[get_embedding_service] = lambda: (
        embedding_service or FakeEmbeddingService()
    )
    app.dependency_overrides[get_vector_index] = lambda: vector_index or VectorIndex()
    app.dependency_overrides[get_generation_service] = lambda: (
        generation_service or FakeGenerationService()
    )
    return TestClient(app)


@pytest.fixture(autouse=True)
def clear_dependency_overrides():
    app.dependency_overrides.clear()
    yield
    app.dependency_overrides.clear()


def build_pdf(page_texts: list[str]) -> bytes:
    document = fitz.open()
    for text in page_texts:
        page = document.new_page()
        if text:
            page.insert_text((72, 72), text)

    return document.tobytes()


def test_upload_document_extracts_pdf_and_marks_ready() -> None:
    client = make_client()
    contents = build_pdf(["Texto de teste do TalkDoc."])

    response = client.post(
        "/api/documents",
        files={"file": ("sample.pdf", contents, "application/pdf")},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["document"]["filename"] == "sample.pdf"
    assert payload["document"]["status"] == "ready"
    assert payload["chunks_count"] == 1


def test_upload_document_rejects_empty_file() -> None:
    client = make_client()

    response = client.post(
        "/api/documents",
        files={"file": ("empty.pdf", b"", "application/pdf")},
    )

    assert response.status_code == 400
    assert "vazio" in response.json()["error"]["message"]


def test_upload_document_rejects_pdf_without_text() -> None:
    client = make_client()
    contents = build_pdf([""])

    response = client.post(
        "/api/documents",
        files={"file": ("blank.pdf", contents, "application/pdf")},
    )

    assert response.status_code == 400
    assert "texto extraivel" in response.json()["error"]["message"]


def test_upload_document_marks_failed_when_embedding_provider_fails() -> None:
    class FailingEmbeddingService:
        def embed_texts(self, texts: list[str]) -> list[list[float]]:
            raise EmbeddingProviderError("network timeout")

    client = make_client(embedding_service=FailingEmbeddingService())
    contents = build_pdf(["Texto que deveria gerar embedding."])

    response = client.post(
        "/api/documents",
        files={"file": ("sample.pdf", contents, "application/pdf")},
    )

    assert response.status_code == 503
    assert response.json()["error"]["message"] == (
        "Embedding provider unavailable. Try again later."
    )


def test_question_endpoint_returns_retrieved_references() -> None:
    embedding_service = FakeEmbeddingService(dimensions=32)
    vector_index = VectorIndex()
    client = make_client(embedding_service=embedding_service, vector_index=vector_index)
    contents = build_pdf(
        [
            "banana fruta madura",
            "contrato aluguel multa rescisao contrato",
        ]
    )

    upload_response = client.post(
        "/api/documents",
        files={"file": ("sample.pdf", contents, "application/pdf")},
    )
    document_id = upload_response.json()["document"]["id"]

    response = client.post(
        "/api/questions",
        json={"document_id": document_id, "question": "contrato aluguel"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["sources"][0]["page"] == 2
    assert payload["sources"][0]["chunk_id"]
    assert "contrato aluguel" in payload["sources"][0]["excerpt"]
