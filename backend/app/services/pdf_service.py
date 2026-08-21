import pymupdf
from pydantic import BaseModel, Field


class PdfExtractionError(ValueError):
    pass


class ExtractedPage(BaseModel):
    page_number: int = Field(ge=1)
    text: str


def extract_pdf_pages(contents: bytes) -> list[ExtractedPage]:
    pages: list[ExtractedPage] = []

    try:
        with pymupdf.open(stream=contents, filetype="pdf") as document:
            for index, page in enumerate(document, start=1):
                pages.append(ExtractedPage(page_number=index, text=page.get_text().strip()))
    except Exception as exc:
        raise PdfExtractionError("Nao foi possivel ler o PDF enviado.") from exc

    if not any(page.text for page in pages):
        raise PdfExtractionError("PDF nao possui texto extraivel.")

    return pages
