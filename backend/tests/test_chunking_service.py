from uuid import uuid4

from app.services.chunking_service import create_document_chunks
from app.services.pdf_service import ExtractedPage


def test_create_document_chunks_keeps_metadata() -> None:
    document_id = uuid4()
    pages = [ExtractedPage(page_number=3, text=" ".join(["palavra"] * 260))]

    chunks = create_document_chunks(document_id, pages)

    assert len(chunks) >= 2
    assert chunks[0].document_id == document_id
    assert chunks[0].chunk_id is not None
    assert chunks[0].page_number == 3
    assert chunks[0].position == 0
    assert chunks[1].position == 1


def test_create_document_chunks_uses_expected_size_and_overlap() -> None:
    document_id = uuid4()
    text = " ".join(f"word{i}" for i in range(300))

    chunks = create_document_chunks(
        document_id,
        [ExtractedPage(page_number=1, text=text)],
        chunk_size=900,
        overlap=180,
    )

    assert len(chunks) > 1
    assert all(len(chunk.text) <= 900 for chunk in chunks[:-1])
    assert chunks[0].text.split()[-1] in chunks[1].text


def test_create_document_chunks_does_not_cut_words_when_spaces_exist() -> None:
    document_id = uuid4()
    text = " ".join(["abcdefghij"] * 250)

    chunks = create_document_chunks(
        document_id,
        [ExtractedPage(page_number=1, text=text)],
        chunk_size=900,
        overlap=180,
    )

    assert all(chunk.text.startswith("abcdefghij") for chunk in chunks)
    assert all(chunk.text.endswith("abcdefghij") for chunk in chunks)
