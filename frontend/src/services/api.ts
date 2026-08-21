import { ChatResponse } from "../types/chat";
import { DocumentUploadResponse } from "../types/document";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export async function uploadDocument(file: File): Promise<DocumentUploadResponse> {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_BASE_URL}/api/documents`, {
    method: "POST",
    body: formData
  });

  if (!response.ok) {
    throw new Error("Falha ao enviar documento.");
  }

  return response.json();
}

export async function sendQuestion(
  documentId: string,
  question: string
): Promise<ChatResponse> {
  const response = await fetch(`${API_BASE_URL}/api/questions`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({ document_id: documentId, question })
  });

  if (!response.ok) {
    throw new Error("Falha ao enviar pergunta.");
  }

  return response.json();
}
