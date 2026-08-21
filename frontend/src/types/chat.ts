export type ChatRole = "user" | "assistant";

export type ChatHistoryMessage = {
  role: ChatRole;
  content: string;
};

export type Source = {
  page: number;
  excerpt: string;
  chunk_id: string;
  score: number;
};

export type ChatResponse = {
  document_id: string;
  answer: string;
  sources: Source[];
};
