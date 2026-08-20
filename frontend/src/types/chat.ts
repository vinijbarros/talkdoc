export type ChatResponse = {
  document_id: string;
  answer: string;
  references: {
    document_id: string;
    chunk_id: string;
    page_number: number;
    position: number;
    text: string;
    score: number;
  }[];
};
