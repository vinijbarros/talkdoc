from uuid import UUID

from app.schemas.chat import AnswerResponse


def answer_question(document_id: UUID, question: str) -> AnswerResponse:
    return (
        AnswerResponse(
            document_id=document_id,
            answer="RAG ainda nao implementado. Pergunta recebida: " f"{question}",
            references=[],
        )
    )
