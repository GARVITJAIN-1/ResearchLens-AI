import type { PaginationMeta } from "@/types/document";

export type MessageRole = "user" | "assistant" | "system";

export type RetrievalStrategy = "hybrid" | "bm25" | "dense";

export interface DirectEvidenceCitation {
  statement: string;
  citation_ids: string[];
}

export interface CitationSourceMetadata {
  citation_id: string;
  chunk_id: string;
  document_id: string;
  document_title: string | null;
  original_filename: string | null;
  authors: string[] | null;
  publication_year: number | null;
  page_number: number;
  section_name: string | null;
  chunk_index: number;
  excerpt: string;
  retrieval_sources: string[];
  dense_score: number | null;
  bm25_score: number | null;
  rrf_score: number | null;
  verified: boolean;
}

export interface AnswerSectionsResponse {
  direct_evidence: DirectEvidenceCitation[];
  explanation: string;
  conflicts_or_gaps: string | null;
}

export interface GroundedAnswerResponse {
  abstained: boolean;
  abstention_reason: string | null;
  grounded: boolean;
  answer_sections: AnswerSectionsResponse;
  citations: CitationSourceMetadata[];
}

export interface RagMetadataSummary {
  retrieval_strategy: RetrievalStrategy;
  embedding_model: string;
  generation_model: string;
  contextualize_prompt_version?: string | null;
  qa_prompt_version: string;
  rewritten_query?: string | null;
  retrieval_latency_ms: number;
  embed_latency_ms?: number | null;
  dense_search_latency_ms?: number | null;
  bm25_search_latency_ms?: number | null;
  fusion_latency_ms?: number | null;
  generation_latency_ms: number;
  retrieved_chunks_count: number;
  hydrated_chunks_count: number;
  context_chunks_used: number;
  context_chars_used: number;
  prompt_tokens: number;
  output_tokens: number;
  total_tokens: number;
}

export interface PersistedRagMetadata extends Partial<RagMetadataSummary> {
  grounded?: boolean;
  abstention_reason?: string | null;
  answer_sections?: AnswerSectionsResponse;
}

export interface MessageResponse {
  id: string;
  conversation_id: string;
  role: MessageRole;
  content: string;
  citations_json: CitationSourceMetadata[];
  abstained: boolean;
  rag_metadata_json: PersistedRagMetadata;
  created_at: string;
  updated_at: string;
}

export interface ConversationCreateRequest {
  title?: string;
  document_scope_ids?: string[];
}

export interface ConversationUpdateRequest {
  title?: string | null;
  document_scope_ids?: string[] | null;
}

export interface ConversationDeleteResponse {
  deleted: boolean;
  conversation_id: string;
}

export interface ConversationResponse {
  id: string;
  user_id: string | null;
  title: string;
  document_scope_ids: string[];
  messages: MessageResponse[];
  created_at: string;
  updated_at: string;
}

export interface ConversationListResponse {
  items: ConversationResponse[];
  pagination: PaginationMeta;
}

export interface ChatTurnRequest {
  question: string;
  document_ids?: string[] | null;
  retrieval_strategy?: RetrievalStrategy | null;
  top_k?: number;
}

export interface ChatTurnResponse {
  conversation_id: string;
  user_message: MessageResponse;
  assistant_message: MessageResponse;
  answer: GroundedAnswerResponse;
  telemetry: RagMetadataSummary;
}

export type DocumentScopeMode = "selected" | "library" | "empty";

export interface NormalizedAssistantView {
  abstained: boolean;
  abstentionReason: string | null;
  grounded: boolean;
  directEvidence: DirectEvidenceCitation[];
  explanation: string;
  conflictsOrGaps: string | null;
  citations: CitationSourceMetadata[];
  telemetry: Partial<RagMetadataSummary> | null;
}
