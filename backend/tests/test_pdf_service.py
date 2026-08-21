import pymupdf
import pytest

from app.services.pdf_service import PdfExtractionError, extract_pdf_pages


def build_pdf(page_texts: list[str]) -> bytes:
    document = pymupdf.open()
    for text in page_texts:
        page = document.new_page()
        if text:
            page.insert_text((72, 72), text)

    return document.tobytes()


def test_extract_pdf_pages_reads_text_page_by_page() -> None:
    contents = build_pdf(["Primeira pagina", "Segunda pagina"])

    pages = extract_pdf_pages(contents)

    assert len(pages) == 2
    assert pages[0].page_number == 1
    assert "Primeira pagina" in pages[0].text
    assert pages[1].page_number == 2
    assert "Segunda pagina" in pages[1].text


def test_extract_pdf_pages_rejects_invalid_pdf() -> None:
    with pytest.raises(PdfExtractionError, match="Nao foi possivel ler"):
        extract_pdf_pages(b"not a real pdf")


def test_extract_pdf_pages_rejects_pdf_without_extractable_text() -> None:
    contents = build_pdf([""])

    with pytest.raises(PdfExtractionError, match="nao possui texto extraivel"):
        extract_pdf_pages(contents)
