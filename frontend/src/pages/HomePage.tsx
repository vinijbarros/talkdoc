import { useState } from "react";

import { ChatPanel } from "../components/ChatPanel";
import { DocumentUploader } from "../components/DocumentUploader";
import { DocumentUploadResponse } from "../types/document";

export function HomePage() {
  const [document, setDocument] = useState<DocumentUploadResponse["document"] | null>(
    null
  );

  return (
    <main className="app-shell">
      <header>
        <h1>TalkDoc</h1>
        <p>Envie um PDF e converse com seu conteudo.</p>
      </header>
      <div className="workspace">
        <DocumentUploader onUploaded={setDocument} />
        <ChatPanel documentId={document?.id ?? null} />
      </div>
    </main>
  );
}
