from uuid import UUID, uuid4

from app.schemas.document import DocumentChunk
from app.services.pdf_service import ExtractedPage

DEFAULT_CHUNK_SIZE = 900
DEFAULT_OVERLAP = 180
MIN_CHUNK_SIZE = 800


def create_document_chunks(
    document_id: UUID,
    pages: list[ExtractedPage],
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_OVERLAP,
) -> list[DocumentChunk]:
    chunks: list[DocumentChunk] = []

    for page in pages:
        normalized_text = " ".join(page.text.split())
        if not normalized_text:
            continue

        start = 0
        position = 0
        text_length = len(normalized_text)

        while start < text_length:
            end = _choose_chunk_end(normalized_text, start, chunk_size)
            chunk_text = normalized_text[start:end].strip()

            if chunk_text:
                chunks.append(
                    DocumentChunk(
                        document_id=document_id,
                        chunk_id=uuid4(),
                        page_number=page.page_number,
                        text=chunk_text,
                        position=position,
                    )
                )
                position += 1

            if end >= text_length:
                break

            start = _choose_next_start(normalized_text, end, overlap)

    return chunks


def _choose_chunk_end(text: str, start: int, chunk_size: int) -> int:
    target = min(start + chunk_size, len(text))
    if target == len(text):
        return target

    min_end = min(start + MIN_CHUNK_SIZE, len(text))
    break_at = text.rfind(" ", min_end, target)
    if break_at == -1:
        break_at = text.rfind(" ", start, target)

    return break_at if break_at > start else target


def _choose_next_start(text: str, end: int, overlap: int) -> int:
    target = max(end - overlap, 0)
    if target == 0:
        return target

    next_space = text.find(" ", target, end)
    if next_space == -1:
        return target

    return next_space + 1
