export type ProcessingStatus = "pending" | "processing" | "ready" | "failed";

export type DocumentStatus = {
  id: string;
  filename: string;
  status: ProcessingStatus;
  created_at: string;
  updated_at: string;
  error_message: string | null;
};

export type DocumentUploadResponse = {
  document_id: string;
  status: ProcessingStatus;
  message: string;
};
