from pydantic import BaseModel


class DocumentUploadResponse(BaseModel):
    filename: str
    characters: int
    message: str
