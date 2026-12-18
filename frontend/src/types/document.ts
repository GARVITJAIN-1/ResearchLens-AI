export type ProcessingStatus =
  | "UPLOADED"
  | "PROCESSING"
  | "COMPLETED"
  | "FAILED"
  | "NEEDS_OCR";

export type EmbeddingStatus =
  | "NOT_STARTED"
  | "PROCESSING"
  | "COMPLETED"
  | "FAILED";

export interface PaginationMeta {
  total: number;
  limit: number;
  offset: number;
}

export interface DocumentItem {
  id: string;
  owner_id: string | null;
  filename: string;
  original_filename: string;
  file_hash: string;
  file_size: number;
  mime_type: string;
  title: string | null;
  authors: string[] | null;
  publication_year: number | null;
  abstract: string | null;
  total_pages: number;
  total_chunks: number;
  processing_status: ProcessingStatus;
  processing_error: string | null;
  metadata_json: Record<string, unknown>;
  embedding_status: EmbeddingStatus;
  embedding_model: string | null;
  embedding_collection: string | null;
  embedded_chunks_count: number;
  embedding_error: string | null;
  embedded_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface DocumentListResponse {
  items: DocumentItem[];
  pagination: PaginationMeta;
}

export interface DocumentChunkItem {
  id: string;
  document_id: string;
  chunk_index: number;
  page_number: number;
  section_name: string | null;
  content: string;
  character_count: number;
  token_count: number;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface DocumentChunkListResponse {
  document_id: string;
  items: DocumentChunkItem[];
  pagination: PaginationMeta;
}

export interface DocumentUploadItem {
  document_id: string;
  filename: string;
  original_filename: string;
  file_hash: string;
  file_size: number;
  processing_status: ProcessingStatus;
}

export interface DuplicateUploadItem {
  original_filename: string;
  file_hash: string;
  existing_document_id: string;
  existing_title: string | null;
  message: string;
}

export interface UploadErrorItem {
  original_filename: string;
  code: string;
  message: string;
}

export interface DocumentUploadResponse {
  uploaded: DocumentUploadItem[];
  duplicates: DuplicateUploadItem[];
  errors: UploadErrorItem[];
  total_received: number;
  total_accepted: number;
  total_rejected: number;
}

export interface DocumentDeleteResponse {
  deleted: boolean;
  document_id: string;
}
