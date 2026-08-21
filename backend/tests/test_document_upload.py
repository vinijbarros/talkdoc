import pymupdf
from fastapi.testclient import TestClient
import pytest

from app.api.dependencies import get_embedding_service, get_generation_service, get_vector_index
from app.main import app
from app.services.document_registry import document_registry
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
    document_registry.clear()
    yield
    app.dependency_overrides.clear()
    document_registry.clear()


def build_pdf(page_texts: list[str]) -> bytes:
    document = pymupdf.open()
    for text in page_texts:
        page = document.new_page()
        if text:
            page.insert_text((72, 72), text)

    return document.tobytes()


def test_upload_document_returns_pending_and_status_becomes_ready() -> None:
    client = make_client()
    contents = build_pdf(["Texto de teste do TalkDoc."])

    response = client.post(
        "/api/documents",
        files={"file": ("sample.pdf", contents, "application/pdf")},
    )

    assert response.status_code == 202
    payload = response.json()
    assert payload["document_id"]
    assert payload["status"] == "pending"

    status_response = client.get(f"/api/documents/{payload['document_id']}/status")
    assert status_response.status_code == 200
    status_payload = status_response.json()
    assert status_payload["filename"] == "sample.pdf"
    assert status_payload["status"] == "ready"


def test_upload_document_sanitizes_client_filename() -> None:
    client = make_client()
    contents = build_pdf(["Texto de teste do TalkDoc."])

    response = client.post(
        "/api/documents",
        files={"file": ("../sample.pdf", contents, "application/pdf")},
    )

    assert response.status_code == 202
    payload = response.json()
    status_response = client.get(f"/api/documents/{payload['document_id']}/status")

    assert status_response.status_code == 200
    assert status_response.json()["filename"] == "sample.pdf"


def test_upload_document_rejects_empty_file() -> None:
    client = make_client()

    response = client.post(
        "/api/documents",
        files={"file": ("empty.pdf", b"", "application/pdf")},
    )

    assert response.status_code == 400
    assert "vazio" in response.json()["error"]["message"]


def test_upload_document_rejects_fake_pdf_before_processing() -> None:
    client = make_client()

    response = client.post(
        "/api/documents",
        files={"file": ("fake.pdf", b"not really a pdf", "application/pdf")},
    )

    assert response.status_code == 400
    assert "PDF valido" in response.json()["error"]["message"]


def test_upload_document_rejects_pdf_without_text() -> None:
    client = make_client()
    contents = build_pdf([""])

    response = client.post(
        "/api/documents",
        files={"file": ("blank.pdf", contents, "application/pdf")},
    )

    assert response.status_code == 202
    payload = response.json()
    status_response = client.get(f"/api/documents/{payload['document_id']}/status")
    assert status_response.status_code == 200
    assert status_response.json()["status"] == "failed"
    assert "texto extraivel" in status_response.json()["error_message"]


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

    assert response.status_code == 202
    payload = response.json()
    status_response = client.get(f"/api/documents/{payload['document_id']}/status")

    assert status_response.status_code == 200
    assert status_response.json()["status"] == "failed"
    assert status_response.json()["error_message"] == (
        "Embedding provider unavailable. Try again later."
    )


def test_question_endpoint_returns_retrieved_sources() -> None:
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
    document_id = upload_response.json()["document_id"]

    response = client.post(
        f"/api/documents/{document_id}/questions",
        json={"question": "contrato aluguel"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["sources"][0]["page"] == 2
    assert payload["sources"][0]["chunk_id"]
    assert "contrato aluguel" in payload["sources"][0]["excerpt"]


def test_question_endpoint_returns_404_for_unknown_document() -> None:
    client = make_client()

    response = client.post(
        "/api/documents/00000000-0000-0000-0000-000000000000/questions",
        json={"question": "contrato aluguel"},
    )

    assert response.status_code == 404


def test_question_endpoint_limits_question_size() -> None:
    client = make_client()
    document = document_registry.create("sample.pdf")

    response = client.post(
        f"/api/documents/{document.id}/questions",
        json={"question": "a" * 2001},
    )

    assert response.status_code == 422


def test_question_endpoint_returns_409_when_document_is_not_ready() -> None:
    client = make_client()
    document = document_registry.create("sample.pdf")

    response = client.post(
        f"/api/documents/{document.id}/questions",
        json={"question": "contrato aluguel"},
    )

    assert response.status_code == 409
