export interface DocumentAnalyticsItem {
  id: string;
  title: string | null;
  original_filename: string;
  publication_year: number | null;
  total_pages: number;
  total_chunks: number;
  embedded_chunks_count: number;
  processing_status: string;
  embedding_status: string;
  embedding_model: string | null;
  embedding_collection: string | null;
  created_at: string;
}

export interface CorpusAnalyticsSummary {
  total_documents: number;
  completed_documents: number;
  embedded_documents: number;
  total_pages: number;
  total_chunks: number;
  actual_chunk_rows: number;
  embedded_chunks: number;
  processing_status_breakdown: Record<string, number>;
  embedding_status_breakdown: Record<string, number>;
  documents: DocumentAnalyticsItem[];
}

export interface QdrantCollectionAnalytics {
  collection_name: string;
  model_name: string;
  exists: boolean;
  vectors_count: number;
  expected_dimension: number;
  actual_dimension: number | null;
  dimension_valid: boolean | null;
  status: string;
}

export interface QdrantAnalyticsSummary {
  connected: boolean;
  connection_mode: string;
  error: string | null;
  total_vectors: number;
  collections: QdrantCollectionAnalytics[];
}

export interface EmbeddingExperimentAnalyticsItem {
  id: string;
  document_id: string | null;
  embedding_model: string;
  collection_name: string;
  num_chunks: number;
  embedding_time_seconds: number;
  total_vector_count: number;
  status: string;
  error_message: string | null;
  created_at: string;
}

export interface EmbeddingTelemetrySummary {
  total_runs: number;
  completed_runs: number;
  failed_runs: number;
  total_chunks_processed: number;
  median_embedding_time_seconds: number | null;
  recent_runs: EmbeddingExperimentAnalyticsItem[];
}

export interface RagQueryTelemetrySummary {
  total_conversations: number;
  total_assistant_turns: number;
  executed_retrieval_turns: number;
  abstained_turns: number;
  median_retrieval_latency_ms: number | null;
  p95_retrieval_latency_ms: number | null;
  median_generation_latency_ms: number | null;
  total_tokens_used: number;
  strategy_counts: Record<string, number>;
}

export interface EvaluationRunSummary {
  filename: string;
  experiment_name: string;
  retrieval_mode: string;
  dataset_name: string | null;
  benchmark_sha256: string | null;
  completed_at_utc: string | null;
  evaluated_questions: number;
  succeeded_questions: number;
  failed_questions: number;
  recall_at_1: number | null;
  recall_at_3: number | null;
  recall_at_5: number | null;
  recall_at_10: number | null;
  precision_at_5: number | null;
  mrr_at_10: number | null;
  ndcg_at_10: number | null;
  hit_rate_at_5: number | null;
  hit_rate_at_10: number | null;
  doc_recall_at_10: number | null;
  median_eval_latency_ms: number | null;
}

export interface SweepConfigSummary {
  config_id: string;
  is_preserved_reference: boolean;
  dense_weight: number;
  bm25_weight: number;
  candidate_k: number;
  recall_at_5: number | null;
  recall_at_10: number | null;
  mrr_at_10: number | null;
  ndcg_at_10: number | null;
  hit_rate_at_10: number | null;
}

export interface EvaluationAnalyticsSummary {
  source_directory: string;
  benchmark_sha256: string | null;
  primary_eval_run: EvaluationRunSummary | null;
  runs: EvaluationRunSummary[];
  sweep_configs: SweepConfigSummary[];
  sweep_caution: string | null;
  error: string | null;
}

export interface AnalyticsOverviewResponse {
  generated_at: string;
  corpus: CorpusAnalyticsSummary;
  qdrant: QdrantAnalyticsSummary;
  embedding_telemetry: EmbeddingTelemetrySummary;
  rag_telemetry: RagQueryTelemetrySummary;
  evaluation: EvaluationAnalyticsSummary;
}
