import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { App } from "./App";
import { ChatPanel } from "./components/ChatPanel";
import { DocumentUploader } from "./components/DocumentUploader";

const originalFetch = globalThis.fetch;

afterEach(() => {
  globalThis.fetch = originalFetch;
  vi.restoreAllMocks();
});

describe("App", () => {
  it("renders the TalkDoc title and upload instructions", () => {
    render(<App />);

    expect(screen.getByRole("heading", { name: "TalkDoc" })).toBeInTheDocument();
    expect(screen.getByText(/somente arquivos pdf/i)).toBeInTheDocument();
  });
});

describe("DocumentUploader", () => {
  it("validates non-PDF files before upload", () => {
    render(<DocumentUploader onDocumentReady={vi.fn()} />);

    const fileInput = screen.getByLabelText(/clique para selecionar/i);
    fireEvent.change(fileInput, {
      target: { files: [new File(["texto"], "notes.txt", { type: "text/plain" })] }
    });

    expect(screen.getByRole("alert")).toHaveTextContent("Selecione um arquivo PDF valido.");
  });

  it("validates PDF extension and content type before upload", () => {
    render(<DocumentUploader onDocumentReady={vi.fn()} />);

    const fileInput = screen.getByLabelText(/clique para selecionar/i);
    fireEvent.change(fileInput, {
      target: { files: [new File(["pdf"], "sample.pdf", { type: "application/octet-stream" })] }
    });

    expect(screen.getByRole("alert")).toHaveTextContent("Selecione um arquivo PDF valido.");
  });

  it("uploads a PDF and shows ready status after polling", async () => {
    const onDocumentReady = vi.fn();
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          document_id: "doc-1",
          status: "pending",
          message: "Documento recebido."
        })
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          id: "doc-1",
          filename: "sample.pdf",
          status: "ready",
          created_at: "2026-08-21T00:00:00Z",
          updated_at: "2026-08-21T00:00:01Z",
          error_message: null
        })
      });
    globalThis.fetch = fetchMock as unknown as typeof fetch;

    render(<DocumentUploader onDocumentReady={onDocumentReady} pollIntervalMs={10} />);

    const fileInput = screen.getByLabelText(/clique para selecionar/i);
    fireEvent.change(fileInput, {
      target: { files: [new File(["pdf"], "sample.pdf", { type: "application/pdf" })] }
    });
    fireEvent.click(screen.getByRole("button", { name: /iniciar processamento/i }));

    await screen.findByText(/aguardando processamento/i);

    await waitFor(() => {
      expect(screen.getByText(/documento pronto/i)).toBeInTheDocument();
    });
    expect(onDocumentReady).toHaveBeenLastCalledWith("doc-1");
  });

  it("shows failed status with a readable message", async () => {
    const onDocumentReady = vi.fn();
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          document_id: "doc-2",
          status: "pending",
          message: "Documento recebido."
        })
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          id: "doc-2",
          filename: "broken.pdf",
          status: "failed",
          created_at: "2026-08-21T00:00:00Z",
          updated_at: "2026-08-21T00:00:01Z",
          error_message: "PDF nao possui texto extraivel."
        })
      });
    globalThis.fetch = fetchMock as unknown as typeof fetch;

    render(<DocumentUploader onDocumentReady={onDocumentReady} pollIntervalMs={10} />);

    fireEvent.change(screen.getByLabelText(/clique para selecionar/i), {
      target: { files: [new File(["pdf"], "broken.pdf", { type: "application/pdf" })] }
    });
    fireEvent.click(screen.getByRole("button", { name: /iniciar processamento/i }));

    await waitFor(() => {
      expect(screen.getByText(/falha no processamento/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/pdf nao possui texto extraivel/i)).toBeInTheDocument();
    expect(onDocumentReady).toHaveBeenLastCalledWith(null);
  });
});



describe("ChatPanel", () => {
  it("shows suggestions and blocks empty questions", () => {
    render(<ChatPanel documentId="doc-ready" />);

    expect(screen.getByText(/comece com uma destas perguntas/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /enviar pergunta/i })).toBeDisabled();
  });

  it("sends a question with Enter and renders answer with sources", async () => {
    let resolveFetch: (value: Response) => void = () => undefined;
    const pendingResponse = new Promise<Response>((resolve) => {
      resolveFetch = resolve;
    });
    const fetchMock = vi.fn().mockReturnValueOnce(pendingResponse);
    globalThis.fetch = fetchMock as unknown as typeof fetch;

    render(<ChatPanel documentId="doc-chat" />);

    const questionInput = screen.getByLabelText("Pergunta");
    fireEvent.change(questionInput, { target: { value: "Qual e o prazo?" } });
    fireEvent.keyDown(questionInput, { key: "Enter", shiftKey: false });

    expect(await screen.findByText("Gerando resposta...")).toBeInTheDocument();

    resolveFetch({
      ok: true,
      json: async () => ({
        document_id: "doc-chat",
        answer: "O prazo e de 30 dias.",
        sources: [
          {
            page: 2,
            excerpt: "O prazo previsto no documento e de 30 dias.",
            chunk_id: "chunk-1",
            score: 0.87
          }
        ]
      })
    } as Response);

    await waitFor(() => {
      expect(screen.getByText("O prazo e de 30 dias.")).toBeInTheDocument();
    });
    expect(screen.getByText("Pagina 2")).toBeInTheDocument();
    expect(screen.getByText("Score 87%")).toBeInTheDocument();
    expect(screen.getByText(/prazo previsto/i)).toBeInTheDocument();
  });

  it("keeps line breaks with Shift Enter", () => {
    render(<ChatPanel documentId="doc-ready" />);

    const textarea = screen.getByLabelText("Pergunta");
    fireEvent.change(textarea, { target: { value: "Linha 1" } });
    fireEvent.keyDown(textarea, { key: "Enter", shiftKey: true });

    expect(textarea).toHaveValue("Linha 1");
  });

  it("shows an error and allows retry", async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({
        ok: false,
        json: async () => ({ error: { message: "AI provider unavailable. Try again later." } })
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          document_id: "doc-error",
          answer: "Resposta apos nova tentativa.",
          sources: []
        })
      });
    globalThis.fetch = fetchMock as unknown as typeof fetch;

    render(<ChatPanel documentId="doc-error" />);

    fireEvent.change(screen.getByLabelText("Pergunta"), { target: { value: "Pergunta" } });
    fireEvent.click(screen.getByRole("button", { name: /enviar pergunta/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent("AI provider unavailable");

    fireEvent.click(screen.getByRole("button", { name: /tentar novamente/i }));

    await waitFor(() => {
      expect(screen.getByText("Resposta apos nova tentativa.")).toBeInTheDocument();
    });
  });

  it("sends only recent local history to the question endpoint", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({
        document_id: "doc-history",
        answer: "Resposta.",
        sources: []
      })
    });
    globalThis.fetch = fetchMock as unknown as typeof fetch;

    render(<ChatPanel documentId="doc-history" />);

    for (let index = 1; index <= 6; index += 1) {
      fireEvent.change(screen.getByLabelText("Pergunta"), {
        target: { value: `Pergunta ${index}` }
      });
      fireEvent.click(screen.getByRole("button", { name: /enviar pergunta/i }));
      await waitFor(() => {
        expect(fetchMock).toHaveBeenCalledTimes(index);
      });
      await waitFor(() => {
        expect(screen.getAllByText("Resposta.")).toHaveLength(index);
      });
    }

    const lastCall = fetchMock.mock.calls[fetchMock.mock.calls.length - 1];
    const lastRequest = JSON.parse(lastCall[1]?.body as string);

    expect(lastRequest.history).toHaveLength(8);
    expect(lastRequest.history[0].content).toBe("Pergunta 2");
    expect(lastRequest.history[lastRequest.history.length - 1].content).toBe("Resposta.");
  });

  it("clears local history when the document changes", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({
        document_id: "doc-a",
        answer: "Resposta do documento anterior.",
        sources: []
      })
    });
    globalThis.fetch = fetchMock as unknown as typeof fetch;

    const { rerender } = render(<ChatPanel documentId="doc-a" />);

    fireEvent.change(screen.getByLabelText("Pergunta"), {
      target: { value: "Pergunta antiga" }
    });
    fireEvent.click(screen.getByRole("button", { name: /enviar pergunta/i }));

    await screen.findByText("Resposta do documento anterior.");

    rerender(<ChatPanel documentId="doc-b" />);

    expect(screen.queryByText("Pergunta antiga")).not.toBeInTheDocument();
    expect(screen.queryByText("Resposta do documento anterior.")).not.toBeInTheDocument();
    expect(screen.getByText(/comece com uma destas perguntas/i)).toBeInTheDocument();
  });
});
