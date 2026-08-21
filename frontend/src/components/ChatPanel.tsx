import { FormEvent, KeyboardEvent, useEffect, useRef, useState } from "react";

import { sendQuestion } from "../services/api";
import { ChatHistoryMessage, Source } from "../types/chat";

type ChatPanelProps = {
  documentId: string | null;
};

type ChatMessage = {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources?: Source[];
};

const HISTORY_LIMIT = 8;
const suggestions = [
  "Resuma os pontos principais do documento.",
  "Quais sao as datas ou prazos importantes?",
  "Existe alguma obrigacao ou responsabilidade mencionada?"
];

export function ChatPanel({ documentId }: ChatPanelProps) {
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [lastFailedQuestion, setLastFailedQuestion] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isSending, setIsSending] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setQuestion("");
    setMessages([]);
    setLastFailedQuestion(null);
    setError(null);
    setIsSending(false);
  }, [documentId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, isSending, error]);

  async function submitQuestion(nextQuestion = question) {
    const trimmedQuestion = nextQuestion.trim();
    if (!trimmedQuestion || !documentId || isSending) return;

    const userMessage: ChatMessage = {
      id: createMessageId(),
      role: "user",
      content: trimmedQuestion
    };
    const history = buildHistory(messages);

    setMessages((current) => [...current, userMessage]);
    setQuestion("");
    setError(null);
    setLastFailedQuestion(null);
    setIsSending(true);

    try {
      const response = await sendQuestion(documentId, trimmedQuestion, history);
      setMessages((current) => [
        ...current,
        {
          id: createMessageId(),
          role: "assistant",
          content: response.answer,
          sources: response.sources
        }
      ]);
    } catch (caught) {
      setLastFailedQuestion(trimmedQuestion);
      setError(caught instanceof Error ? caught.message : "Nao foi possivel gerar a resposta.");
    } finally {
      setIsSending(false);
    }
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void submitQuestion();
  }

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      void submitQuestion();
    }
  }

  function handleRetry() {
    if (lastFailedQuestion) {
      void submitQuestion(lastFailedQuestion);
    }
  }

  const canSend = Boolean(documentId) && Boolean(question.trim()) && !isSending;

  return (
    <section className="panel chat-panel" aria-labelledby="chat-title">
      <div className="section-heading">
        <div>
          <h2 id="chat-title">Chat</h2>
          <p>{documentId ? "Pergunte sobre o PDF processado." : "O chat ficara disponivel depois que o documento estiver pronto."}</p>
        </div>
      </div>

      <div className="messages" aria-live="polite">
        {documentId && messages.length === 0 && !isSending && (
          <div className="empty-chat">
            <p>Comece com uma destas perguntas:</p>
            <div className="suggestions" aria-label="Sugestoes de perguntas">
              {suggestions.map((suggestion) => (
                <button
                  type="button"
                  className="suggestion-button"
                  key={suggestion}
                  onClick={() => setQuestion(suggestion)}
                >
                  {suggestion}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((message) => (
          <article className={`message message-${message.role}`} key={message.id}>
            <div className="message-bubble">
              <span className="message-author">{message.role === "user" ? "Voce" : "TalkDoc"}</span>
              <p>{message.content}</p>
            </div>
            {message.sources && message.sources.length > 0 && (
              <div className="sources" aria-label="Referencias da resposta">
                <h3>Referencias</h3>
                {message.sources.map((source) => (
                  <div className="source-item" key={source.chunk_id}>
                    <div className="source-meta">
                      <strong>Pagina {source.page}</strong>
                      <span>Score {formatScore(source.score)}</span>
                    </div>
                    <p>{source.excerpt}</p>
                  </div>
                ))}
              </div>
            )}
          </article>
        ))}

        {isSending && (
          <div className="message message-assistant" role="status">
            <div className="message-bubble">
              <span className="message-author">TalkDoc</span>
              <p>Gerando resposta...</p>
            </div>
          </div>
        )}

        {error && (
          <div className="error-message chat-error" role="alert">
            <p>{error}</p>
            {lastFailedQuestion && (
              <button type="button" className="secondary-button" onClick={handleRetry} disabled={isSending}>
                Tentar novamente
              </button>
            )}
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      <form className="chat-form" onSubmit={handleSubmit}>
        <label htmlFor="question-input">Pergunta</label>
        <textarea
          id="question-input"
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Digite sua pergunta sobre o PDF"
          rows={3}
          disabled={!documentId || isSending}
        />
        <button type="submit" disabled={!canSend}>
          {isSending ? "Enviando..." : "Enviar pergunta"}
        </button>
      </form>
    </section>
  );
}

function buildHistory(messages: ChatMessage[]): ChatHistoryMessage[] {
  return messages.slice(-HISTORY_LIMIT).map((message) => ({
    role: message.role,
    content: message.content
  }));
}

function formatScore(score: number): string {
  return `${Math.round(score * 100)}%`;
}

function createMessageId(): string {
  return globalThis.crypto?.randomUUID?.() ?? Math.random().toString(36).slice(2);
}
