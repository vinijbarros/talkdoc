export type DocumentUploadResponse = {
  document: {
    id: string;
    filename: string;
    status: "pending" | "processing" | "ready" | "failed";
    created_at: string;
    updated_at: string;
    error_message: string | null;
  };
  chunks_count: number;
  message: string;
};
