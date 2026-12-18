import type { EmbeddingStatus, ProcessingStatus } from "@/types/document";

export interface EmbeddingModelInfo {
  model_name: string;
  short_name: string;
  model_version: string;
  provider?: string;
  dimension: number;
  normalize_embeddings: boolean;
  passage_prefix: string;
  query_prefix: string;
  max_seq_length: number;
  collection_name: string;
  description: string;
}

export interface EmbeddingModelsResponse {
  default_model: string;
  models: EmbeddingModelInfo[];
}

export interface DocumentEmbeddingStatus {
  document_id: string;
  processing_status: ProcessingStatus;
  embedding_status: EmbeddingStatus;
  embedding_model: string | null;
  embedding_collection: string | null;
  embedded_chunks_count: number;
  total_chunks: number;
  embedding_error: string | null;
  embedded_at: string | null;
  qdrant_vector_count: number | null;
}

export interface EmbeddingExperiment {
  id: string;
  document_id: string | null;
  embedding_model: string;
  model_version: string;
  collection_name: string;
  chunking_config: Record<string, unknown>;
  num_documents: number;
  num_chunks: number;
  embedding_time_seconds: number;
  total_vector_count: number;
  hardware_info: Record<string, unknown>;
  status: string;
  error_message: string | null;
  created_at: string;
}

export interface EmbeddingOperationResponse {
  document: DocumentEmbeddingStatus;
  experiment: EmbeddingExperiment;
}

export interface CollectionStatus {
  collection_name: string;
  model_name: string;
  expected_dimension: number;
  exists: boolean;
  actual_dimension: number | null;
  dimension_valid: boolean | null;
  vectors_count: number;
  status: string;
}

export interface CollectionsListResponse {
  qdrant_connected: boolean;
  connection_mode: string;
  error: string | null;
  collections: CollectionStatus[];
}

export interface EmbeddingServiceStatusResponse {
  qdrant_connected: boolean;
  qdrant_mode: string;
  qdrant_error: string | null;
  default_model: string;
  hardware: {
    provider?: string;
    execution_mode?: string;
    device?: string;
    cuda_available?: boolean;
    gpu_name?: string | null;
    python_version?: string;
    platform?: string;
  };
  total_documents: number;
  eligible_documents: number;
  embedded_documents: number;
  total_embedded_vectors: number;
  recent_experiments: EmbeddingExperiment[];
}
