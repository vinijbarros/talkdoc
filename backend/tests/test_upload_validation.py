import pytest

from app.services.upload_validation_service import (
    UploadValidationError,
    validate_pdf_upload,
)


def test_validate_pdf_upload_accepts_valid_pdf_metadata() -> None:
    validate_pdf_upload("sample.pdf", "application/pdf", b"%PDF-1.7", 100)


def test_validate_pdf_upload_rejects_invalid_extension() -> None:
    with pytest.raises(UploadValidationError, match="extensao"):
        validate_pdf_upload("sample.txt", "application/pdf", b"content", 100)


def test_validate_pdf_upload_rejects_invalid_content_type() -> None:
    with pytest.raises(UploadValidationError, match="content-type"):
        validate_pdf_upload("sample.pdf", "text/plain", b"content", 100)


def test_validate_pdf_upload_rejects_empty_file() -> None:
    with pytest.raises(UploadValidationError, match="vazio"):
        validate_pdf_upload("sample.pdf", "application/pdf", b"", 100)


def test_validate_pdf_upload_rejects_file_larger_than_limit() -> None:
    with pytest.raises(UploadValidationError, match="tamanho maximo"):
        validate_pdf_upload("sample.pdf", "application/pdf", b"123456", 5)


def test_validate_pdf_upload_rejects_content_without_pdf_header() -> None:
    with pytest.raises(UploadValidationError, match="PDF valido"):
        validate_pdf_upload("sample.pdf", "application/pdf", b"not really a pdf", 100)
