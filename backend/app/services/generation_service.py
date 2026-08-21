from typing import Protocol

from google import genai
from google.genai import types

from app.core.config import settings


class GenerationProviderError(RuntimeError):
    pass


class GenerationService(Protocol):
    def generate_answer(self, prompt: str, system_instruction: str) -> str:
        pass


class GeminiGenerationService:
    def __init__(self, model: str = settings.gemini_chat_model) -> None:
        self.model = model
        self.client = genai.Client(api_key=settings.google_api_key)

    def generate_answer(self, prompt: str, system_instruction: str) -> str:
        if not settings.google_api_key:
            raise GenerationProviderError("Generation provider is not configured.")

        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.2,
                ),
            )
        except Exception as exc:
            raise GenerationProviderError("Generation provider unavailable.") from exc

        answer = (response.text or "").strip()
        if not answer:
            raise GenerationProviderError("Generation provider returned an empty answer.")
        return answer


class FakeGenerationService:
    def __init__(self, answer: str | None = None) -> None:
        self.answer = answer
        self.last_prompt: str | None = None
        self.last_system_instruction: str | None = None

    def generate_answer(self, prompt: str, system_instruction: str) -> str:
        self.last_prompt = prompt
        self.last_system_instruction = system_instruction
        if self.answer is not None:
            return self.answer
        if "Nenhum trecho relevante foi recuperado." in prompt:
            return "Nao encontrei essa informacao no contexto recuperado."
        return "Resposta fundamentada no contexto recuperado."


gemini_generation_service = GeminiGenerationService()
