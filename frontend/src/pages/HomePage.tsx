import { ChatPanel } from "../components/ChatPanel";
import { DocumentUploader } from "../components/DocumentUploader";

export function HomePage() {
  return (
    <main className="app-shell">
      <header>
        <h1>TalkDoc</h1>
        <p>Envie um PDF e converse com seu conteudo.</p>
      </header>
      <div className="workspace">
        <DocumentUploader />
        <ChatPanel />
      </div>
    </main>
  );
}
