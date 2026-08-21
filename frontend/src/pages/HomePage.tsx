import { useState } from "react";

import { ChatPanel } from "../components/ChatPanel";
import { DocumentUploader } from "../components/DocumentUploader";

export function HomePage() {
  const [readyDocumentId, setReadyDocumentId] = useState<string | null>(null);

  return (
    <main className="app-shell">
      <header className="app-header">
        <div>
          <h1>TalkDoc</h1>
          <p>Envie um PDF, acompanhe o processamento e converse com o conteudo.</p>
        </div>
      </header>

      <div className="workspace">
        <DocumentUploader onDocumentReady={setReadyDocumentId} />
        <ChatPanel documentId={readyDocumentId} />
      </div>
    </main>
  );
}
