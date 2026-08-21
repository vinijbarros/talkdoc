import { FormEvent, useState } from "react";

import { sendQuestion } from "../services/api";

type ChatPanelProps = {
  documentId: string | null;
};

export function ChatPanel({ documentId }: ChatPanelProps) {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [isLoading, setIsLoading] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!question.trim() || documentId === null) return;

    setIsLoading(true);
    const response = await sendQuestion(documentId, question);
    setAnswer(response.answer);
    setIsLoading(false);
  }

  return (
    <section className="panel">
      <h2>Conversa</h2>
      <form onSubmit={handleSubmit} className="stack">
        <textarea
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          placeholder="Pergunte algo sobre o PDF"
          rows={5}
        />
        <button type="submit" disabled={isLoading || documentId === null}>
          {isLoading ? "Enviando..." : "Perguntar"}
        </button>
      </form>
      {answer && <p className="answer">{answer}</p>}
    </section>
  );
}
