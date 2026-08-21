import { ChatHistoryMessage, ChatResponse } from "../types/chat";
import { DocumentStatus, DocumentUploadResponse } from "../types/document";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

async function parseError(response: Response, fallback: string): Promise<Error> {
  try {
    const payload = await response.json();
    return new Error(payload?.error?.message ?? fallback);
  } catch {
    return new Error(fallback);
  }
}

export async function uploadDocument(file: File): Promise<DocumentUploadResponse> {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_BASE_URL}/api/documents`, {
    method: "POST",
    body: formData
  });

  if (!response.ok) {
    throw await parseError(response, "Falha ao enviar documento.");
  }

  return response.json();
}

export async function getDocumentStatus(documentId: string): Promise<DocumentStatus> {
  const response = await fetch(`${API_BASE_URL}/api/documents/${documentId}/status`);

  if (!response.ok) {
    throw await parseError(response, "Falha ao consultar status do documento.");
  }

  return response.json();
}

export async function sendQuestion(
  documentId: string,
  question: string,
  history: ChatHistoryMessage[] = []
): Promise<ChatResponse> {
  const response = await fetch(`${API_BASE_URL}/api/documents/${documentId}/questions`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({ question, history })
  });

  if (!response.ok) {
    throw await parseError(response, "Falha ao enviar pergunta.");
  }

  return response.json();
}
