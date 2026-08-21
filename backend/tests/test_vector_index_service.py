from uuid import uuid4

from app.schemas.document import DocumentChunk
from app.services.embedding_service import FakeEmbeddingService
from app.services.vector_index_service import VectorIndex


def make_chunk(document_id, text: str, page_number: int, position: int) -> DocumentChunk:
    return DocumentChunk(
        document_id=document_id,
        chunk_id=uuid4(),
        page_number=page_number,
        text=text,
        position=position,
    )


def test_vector_index_returns_semantically_closest_chunks_with_fake_embeddings() -> None:
    document_id = uuid4()
    chunks = [
        make_chunk(document_id, "banana fruta madura banana", 1, 0),
        make_chunk(document_id, "contrato aluguel multa rescisao", 2, 1),
        make_chunk(document_id, "receita bolo chocolate forno", 3, 2),
    ]
    embedding_service = FakeEmbeddingService(dimensions=32)
    index = VectorIndex()
    index.add_document(
        document_id,
        chunks,
        embedding_service.embed_texts([chunk.text for chunk in chunks]),
    )

    query_embedding = embedding_service.embed_texts(["clausula contrato aluguel"])[0]
    results = index.search(document_id, query_embedding, top_k=2)

    assert len(results) == 2
    assert results[0].chunk.text == "contrato aluguel multa rescisao"
    assert results[0].chunk.page_number == 2
    assert results[0].chunk.chunk_id == chunks[1].chunk_id
    assert results[0].score > results[1].score


def test_vector_index_returns_empty_for_unknown_document() -> None:
    index = VectorIndex()

    assert index.search(uuid4(), [1.0, 0.0], top_k=3) == []
