import { DragEvent, useEffect, useRef, useState } from "react";

import { getDocumentStatus, uploadDocument } from "../services/api";
import { DocumentStatus, DocumentUploadResponse, ProcessingStatus } from "../types/document";

const DEFAULT_MAX_SIZE_BYTES = 10 * 1024 * 1024;
const MAX_UPLOAD_SIZE_BYTES = Number(
  import.meta.env.VITE_MAX_UPLOAD_SIZE_BYTES ?? DEFAULT_MAX_SIZE_BYTES
);

type DocumentUploaderProps = {
  onDocumentReady: (documentId: string | null) => void;
  pollIntervalMs?: number;
};

const statusLabels: Record<ProcessingStatus, string> = {
  pending: "Aguardando processamento",
  processing: "Processando documento",
  ready: "Documento pronto",
  failed: "Falha no processamento"
};

export function DocumentUploader({ onDocumentReady, pollIntervalMs = 1500 }: DocumentUploaderProps) {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploadResponse, setUploadResponse] = useState<DocumentUploadResponse | null>(null);
  const [status, setStatus] = useState<DocumentStatus | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (!uploadResponse) return;

    const terminalStatus = status?.status;
    if (terminalStatus === "ready" || terminalStatus === "failed") return;

    let isActive = true;
    const intervalId = window.setInterval(async () => {
      try {
        const response = await getDocumentStatus(uploadResponse.document_id);
        if (!isActive) return;
        setStatus(response);

        if (response.status === "ready") {
          onDocumentReady(response.id);
          window.clearInterval(intervalId);
        }

        if (response.status === "failed") {
          onDocumentReady(null);
          window.clearInterval(intervalId);
        }
      } catch (caught) {
        if (!isActive) return;
        setError(caught instanceof Error ? caught.message : "Nao foi possivel consultar o status.");
        window.clearInterval(intervalId);
      }
    }, pollIntervalMs);

    return () => {
      isActive = false;
      window.clearInterval(intervalId);
    };
  }, [onDocumentReady, pollIntervalMs, status?.status, uploadResponse]);

  function handleSelectFile(file: File | null) {
    setError(null);
    setUploadResponse(null);
    setStatus(null);
    onDocumentReady(null);

    if (!file) {
      setSelectedFile(null);
      return;
    }

    const validationError = validateFile(file);
    if (validationError) {
      setSelectedFile(null);
      setError(validationError);
      return;
    }

    setSelectedFile(file);
  }

  async function handleStartProcessing() {
    if (!selectedFile) return;

    setIsUploading(true);
    setError(null);

    try {
      const response = await uploadDocument(selectedFile);
      setUploadResponse(response);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Nao foi possivel enviar o PDF.");
    } finally {
      setIsUploading(false);
    }
  }

  function handleDrop(event: DragEvent<HTMLLabelElement>) {
    event.preventDefault();
    setIsDragging(false);
    handleSelectFile(event.dataTransfer.files.item(0));
  }

  function resetDocument() {
    setSelectedFile(null);
    setUploadResponse(null);
    setStatus(null);
    setError(null);
    onDocumentReady(null);
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  }

  const currentStatus = status?.status ?? uploadResponse?.status;
  const isWorking = isUploading || currentStatus === "pending" || currentStatus === "processing";

  return (
    <section className="panel" aria-labelledby="document-title">
      <div className="section-heading">
        <div>
          <h2 id="document-title">Documento</h2>
          <p>Envie um arquivo PDF para preparar a conversa.</p>
        </div>
        {(selectedFile || uploadResponse) && (
          <button type="button" className="secondary-button" onClick={resetDocument}>
            Trocar documento
          </button>
        )}
      </div>

      <label
        className={`dropzone ${isDragging ? "dropzone-active" : ""}`}
        onDragOver={(event) => {
          event.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={handleDrop}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept="application/pdf"
          onChange={(event) => handleSelectFile(event.target.files?.[0] ?? null)}
        />
        <span className="dropzone-title">Clique para selecionar ou arraste o PDF aqui</span>
        <span className="dropzone-hint">Somente arquivos PDF de ate {formatFileSize(MAX_UPLOAD_SIZE_BYTES)}.</span>
      </label>

      {selectedFile && (
        <div className="file-summary" aria-label="Arquivo selecionado">
          <span>{selectedFile.name}</span>
          <strong>{formatFileSize(selectedFile.size)}</strong>
        </div>
      )}

      {error && <p className="error-message" role="alert">{error}</p>}

      {currentStatus && (
        <div className={`status-box status-${currentStatus}`} role="status">
          <div className="status-row">
            <span>{statusLabels[currentStatus]}</span>
            <strong>{currentStatus}</strong>
          </div>
          {isWorking && <div className="progress-bar"><span /></div>}
          {status?.error_message && <p>{status.error_message}</p>}
        </div>
      )}

      <button
        type="button"
        onClick={handleStartProcessing}
        disabled={!selectedFile || isWorking}
      >
        {isUploading ? "Enviando..." : "Iniciar processamento"}
      </button>
    </section>
  );
}

function validateFile(file: File): string | null {
  const hasPdfExtension = file.name.toLowerCase().endsWith(".pdf");
  const hasPdfType = file.type === "application/pdf";

  if (!hasPdfExtension || !hasPdfType) {
    return "Selecione um arquivo PDF valido.";
  }

  if (file.size === 0) {
    return "O arquivo PDF esta vazio.";
  }

  if (file.size > MAX_UPLOAD_SIZE_BYTES) {
    return `O PDF deve ter no maximo ${formatFileSize(MAX_UPLOAD_SIZE_BYTES)}.`;
  }

  return null;
}

function formatFileSize(bytes: number): string {
  if (bytes < 1024 * 1024) {
    return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  }

  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}
