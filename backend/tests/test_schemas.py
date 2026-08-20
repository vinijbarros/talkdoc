from uuid import uuid4

from pydantic import ValidationError
import pytest

from app.schemas.chat import AnswerResponse, QuestionRequest, Reference
from app.schemas.document import DocumentProcessingStatus, DocumentStatus
from app.services.document_registry import DocumentRegistry


def test_document_registry_creates_pending_document() -> None:
    registry = DocumentRegistry()

    document = registry.create("sample.pdf")

    assert document.filename == "sample.pdf"
    assert document.status == DocumentProcessingStatus.pending
    assert registry.get(document.id) == document


def test_document_status_accepts_all_processing_states() -> None:
    registry = DocumentRegistry()
    document = registry.create("sample.pdf")

    for status in DocumentProcessingStatus:
        updated = registry.update_status(document.id, status)

        assert isinstance(updated, DocumentStatus)
        assert updated.status == status


def test_question_request_requires_non_empty_question() -> None:
    with pytest.raises(ValidationError):
        QuestionRequest(document_id=uuid4(), question="")


def test_answer_response_supports_references() -> None:
    document_id = uuid4()
    response = AnswerResponse(
        document_id=document_id,
        answer="Resposta provisoria.",
        references=[
            Reference(
                document_id=document_id,
                chunk_id=uuid4(),
                page_number=1,
                position=0,
                text="Trecho recuperado.",
                score=0.8,
            )
        ],
    )

    assert response.document_id == document_id
    assert response.references[0].score == 0.8
