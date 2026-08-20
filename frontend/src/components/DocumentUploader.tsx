import { ChangeEvent, useState } from "react";

import { uploadDocument } from "../services/api";
import { DocumentUploadResponse } from "../types/document";

type DocumentUploaderProps = {
  onUploaded: (document: DocumentUploadResponse["document"]) => void;
};

export function DocumentUploader({ onUploaded }: DocumentUploaderProps) {
  const [result, setResult] = useState<DocumentUploadResponse | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  async function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) return;

    setIsLoading(true);
    const response = await uploadDocument(file);
    setResult(response);
    onUploaded(response.document);
    setIsLoading(false);
  }

  return (
    <section className="panel">
      <h2>Documento</h2>
      <input type="file" accept="application/pdf" onChange={handleFileChange} />
      {isLoading && <p>Processando PDF...</p>}
      {result && (
        <p>
          {result.document.filename}: status {result.document.status}.
        </p>
      )}
    </section>
  );
}
