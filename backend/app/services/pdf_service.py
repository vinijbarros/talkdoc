import fitz
from fastapi import HTTPException, UploadFile


async def extract_pdf_text(file: UploadFile) -> str:
    if file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    contents = await file.read()

    try:
        with fitz.open(stream=contents, filetype="pdf") as document:
            return "\n".join(page.get_text() for page in document)
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Could not read PDF file.") from exc
