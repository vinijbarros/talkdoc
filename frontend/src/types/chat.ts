export type ChatResponse = {
  document_id: string;
  answer: string;
  references: {
    document_id: string;
    chunk_index: number;
    text: string;
    score: number;
  }[];
};
