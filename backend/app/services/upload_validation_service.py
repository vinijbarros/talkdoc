from pathlib import PurePath

from app.core.config import settings


class UploadValidationError(ValueError):
    pass


def validate_pdf_upload(
    filename: str | None,
    content_type: str | None,
    contents: bytes,
    max_size_bytes: int | None = None,
) -> None:
    limit = max_size_bytes or settings.max_upload_size_bytes
    normalized_filename = filename or ""
    suffix = PurePath(normalized_filename).suffix.lower()

    if suffix != ".pdf":
        raise UploadValidationError("Arquivo deve ter extensao .pdf.")

    if content_type != "application/pdf":
        raise UploadValidationError("Arquivo deve ser enviado com content-type application/pdf.")

    if len(contents) == 0:
        raise UploadValidationError("Arquivo PDF esta vazio.")

    if len(contents) > limit:
        raise UploadValidationError(
            f"Arquivo PDF excede o tamanho maximo de {limit} bytes."
        )

    if b"%PDF-" not in contents[:1024]:
        raise UploadValidationError("Arquivo enviado nao parece ser um PDF valido.")
