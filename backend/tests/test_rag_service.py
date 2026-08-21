from uuid import uuid4

import pytest

from app.schemas.document import DocumentChunk, DocumentProcessingStatus
from app.services.document_registry import DocumentRegistry
from app.services.embedding_service import FakeEmbeddingService
from app.services.generation_service import FakeGenerationService
from app.services.rag_service import (
    DocumentNotFoundError,
    DocumentNotReadyError,
    answer_question,
)
from app.services.vector_index_service import VectorIndex


def make_chunk(document_id, text: str, page: int, position: int) -> DocumentChunk:
    return DocumentChunk(
        document_id=document_id,
        chunk_id=uuid4(),
        page_number=page,
        text=text,
        position=position,
    )


def index_ready_document(
    registry: DocumentRegistry,
    index: VectorIndex,
    embedding_service: FakeEmbeddingService,
):
    document = registry.create("sample.pdf")
    chunks = [
        make_chunk(document.id, "banana fruta madura", 1, 0),
        make_chunk(document.id, "contrato aluguel multa rescisao", 2, 1),
    ]
    registry.set_chunks(document.id, chunks)
    registry.update_status(document.id, DocumentProcessingStatus.ready)
    index.add_document(
        document.id,
        chunks,
        embedding_service.embed_texts([chunk.text for chunk in chunks]),
    )
    return document, chunks


def test_rag_answer_is_grounded_and_returns_sources() -> None:
    registry = DocumentRegistry()
    index = VectorIndex()
    embedding_service = FakeEmbeddingService(dimensions=32)
    generation_service = FakeGenerationService(answer="A multa esta no contrato de aluguel.")
    document, chunks = index_ready_document(registry, index, embedding_service)

    response = answer_question(
        document_id=document.id,
        question="Onde esta a multa do aluguel?",
        history=[],
        document_registry=registry,
        embedding_service=embedding_service,
        vector_index=index,
        generation_service=generation_service,
        top_k=5,
    )

    assert response.answer == "A multa esta no contrato de aluguel."
    assert response.sources[0].page == 2
    assert response.sources[0].chunk_id == chunks[1].chunk_id
    assert "contrato aluguel" in response.sources[0].excerpt
    assert generation_service.last_system_instruction is not None
    assert "Responda somente com base no contexto" in generation_service.last_system_instruction


def test_rag_rejects_unknown_document() -> None:
    with pytest.raises(DocumentNotFoundError):
        answer_question(
            document_id=uuid4(),
            question="Pergunta",
            history=[],
            document_registry=DocumentRegistry(),
            embedding_service=FakeEmbeddingService(),
            vector_index=VectorIndex(),
            generation_service=FakeGenerationService(),
        )


def test_rag_rejects_processing_document() -> None:
    registry = DocumentRegistry()
    document = registry.create("sample.pdf")
    registry.update_status(document.id, DocumentProcessingStatus.processing)

    with pytest.raises(DocumentNotReadyError):
        answer_question(
            document_id=document.id,
            question="Pergunta",
            history=[],
            document_registry=registry,
            embedding_service=FakeEmbeddingService(),
            vector_index=VectorIndex(),
            generation_service=FakeGenerationService(),
        )


def test_rag_returns_clear_answer_when_context_is_insufficient() -> None:
    registry = DocumentRegistry()
    document = registry.create("sample.pdf")
    registry.update_status(document.id, DocumentProcessingStatus.ready)
    generation_service = FakeGenerationService()

    response = answer_question(
        document_id=document.id,
        question="Qual e o prazo de garantia?",
        history=[],
        document_registry=registry,
        embedding_service=FakeEmbeddingService(),
        vector_index=VectorIndex(),
        generation_service=generation_service,
    )

    assert response.answer == "Nao encontrei essa informacao no contexto recuperado."
    assert response.sources == []
    assert generation_service.last_prompt is not None
    assert "Nenhum trecho relevante foi recuperado." in generation_service.last_prompt
