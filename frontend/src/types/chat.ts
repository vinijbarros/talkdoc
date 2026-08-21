export type ChatResponse = {
  document_id: string;
  answer: string;
  sources: {
    page: number;
    excerpt: string;
    chunk_id: string;
    score: number;
  }[];
};
