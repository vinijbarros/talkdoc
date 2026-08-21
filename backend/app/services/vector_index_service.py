from dataclasses import dataclass
from uuid import UUID

import numpy as np

from app.schemas.document import DocumentChunk


@dataclass(frozen=True)
class SearchResult:
    chunk: DocumentChunk
    score: float


class VectorIndex:
    def __init__(self) -> None:
        self._chunks_by_document: dict[UUID, list[DocumentChunk]] = {}
        self._vectors_by_document: dict[UUID, np.ndarray] = {}

    def add_document(
        self,
        document_id: UUID,
        chunks: list[DocumentChunk],
        embeddings: list[list[float]],
    ) -> None:
        if len(chunks) != len(embeddings):
            raise ValueError("Chunk count and embedding count must match.")

        vectors = np.asarray(embeddings, dtype=np.float32)
        if vectors.ndim != 2:
            raise ValueError("Embeddings must be a two-dimensional matrix.")

        self._chunks_by_document[document_id] = chunks
        self._vectors_by_document[document_id] = vectors

    def search(
        self,
        document_id: UUID,
        query_embedding: list[float],
        top_k: int,
    ) -> list[SearchResult]:
        chunks = self._chunks_by_document.get(document_id, [])
        vectors = self._vectors_by_document.get(document_id)

        if vectors is None or not chunks:
            return []

        query = np.asarray(query_embedding, dtype=np.float32)
        if query.ndim != 1 or query.shape[0] != vectors.shape[1]:
            raise ValueError("Query embedding dimension does not match index.")

        scores = vectors @ query
        result_count = min(top_k, len(chunks))
        ranked_indexes = np.argsort(scores)[::-1][:result_count]

        return [
            SearchResult(chunk=chunks[index], score=float(scores[index]))
            for index in ranked_indexes
        ]

    def clear(self) -> None:
        self._chunks_by_document.clear()
        self._vectors_by_document.clear()


vector_index = VectorIndex()
