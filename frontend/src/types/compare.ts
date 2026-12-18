import type {
  GroundedAnswerResponse,
  RagMetadataSummary,
  RetrievalStrategy,
} from "./chat";

export type ComparisonDimension =
  | "methodology"
  | "datasets_benchmarks"
  | "key_findings"
  | "limitations";

export interface CompareRequest {
  paper_1_id: string;
  paper_2_id: string;
  dimension: ComparisonDimension;
  retrieval_strategy?: RetrievalStrategy | null;
  top_k?: number;
}

export interface ComparePaperResult {
  document_id: string;
  document_title: string | null;
  original_filename: string;
  authors: string[] | null;
  publication_year: number | null;
  answer: GroundedAnswerResponse;
  telemetry: RagMetadataSummary;
}

export interface CompareResponse {
  dimension: ComparisonDimension;
  dimension_label: string;
  query_used: string;
  paper_1: ComparePaperResult;
  paper_2: ComparePaperResult;
}
