import type {
  AnswerSectionsResponse,
  ChatTurnResponse,
  CitationSourceMetadata,
  DirectEvidenceCitation,
  DocumentScopeMode,
  MessageResponse,
  NormalizedAssistantView,
  PersistedRagMetadata,
  RagMetadataSummary,
  RetrievalStrategy,
} from "../types/chat";

/**
 * Resolve the exact `document_ids` value for `POST /api/conversations/{id}/messages`.
 *
 * CRITICAL CONTRACT:
 * - `"library"` -> `null` (entire authorized library / conversation fallback)
 * - `"empty"`   -> `[]`   (explicit empty scope: backend Gate 1 abstains without retrieval)
 * - `"selected"`-> deduplicated `selectedDocumentIds` array (`[]` if none selected)
 *
 * Never coerce an explicit empty array `[]` into `null`.
 */
export function resolveTurnDocumentIds(
  mode: DocumentScopeMode,
  selectedDocumentIds: readonly string[]
): string[] | null {
  if (mode === "library") {
    return null;
  }
  if (mode === "empty") {
    return [];
  }
  return Array.from(new Set(selectedDocumentIds.filter((id) => id.trim().length > 0)));
}

/**
 * Derive initial chat scope mode and selected IDs from a conversation or URL `?docs=` parameter.
 */
export function deriveInitialScope(
  conversationScopeIds: readonly string[] | undefined,
  urlDocIdsParam: string | null | undefined
): { mode: DocumentScopeMode; selectedIds: string[] } {
  if (urlDocIdsParam !== null && urlDocIdsParam !== undefined) {
    const parsed = Array.from(
      new Set(
        urlDocIdsParam
          .split(",")
          .map((item) => item.trim())
          .filter(Boolean)
      )
    );
    if (parsed.length > 0) {
      return { mode: "selected", selectedIds: parsed };
    }
  }

  const normalized = Array.from(
    new Set((conversationScopeIds ?? []).map((item) => item.trim()).filter(Boolean))
  );
  if (normalized.length > 0) {
    return { mode: "selected", selectedIds: normalized };
  }
  return { mode: "library", selectedIds: [] };
}

function isObjectRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function sanitizeDirectEvidence(raw: unknown): DirectEvidenceCitation[] {
  if (!Array.isArray(raw)) return [];
  const items: DirectEvidenceCitation[] = [];
  for (const entry of raw) {
    if (!isObjectRecord(entry)) continue;
    const statement = typeof entry.statement === "string" ? entry.statement.trim() : "";
    const citationIds = Array.isArray(entry.citation_ids)
      ? entry.citation_ids.filter((id): id is string => typeof id === "string" && id.trim().length > 0)
      : [];
    if (statement) {
      items.push({ statement, citation_ids: citationIds });
    }
  }
  return items;
}

function sanitizeAnswerSections(raw: unknown, fallbackExplanation: string): AnswerSectionsResponse {
  if (!isObjectRecord(raw)) {
    return {
      direct_evidence: [],
      explanation: fallbackExplanation,
      conflicts_or_gaps: null,
    };
  }
  const explanation =
    typeof raw.explanation === "string" ? raw.explanation : fallbackExplanation;
  const conflicts =
    typeof raw.conflicts_or_gaps === "string" && raw.conflicts_or_gaps.trim().length > 0
      ? raw.conflicts_or_gaps
      : null;
  return {
    direct_evidence: sanitizeDirectEvidence(raw.direct_evidence),
    explanation,
    conflicts_or_gaps: conflicts,
  };
}

export function sanitizeCitations(raw: unknown): CitationSourceMetadata[] {
  if (!Array.isArray(raw)) return [];
  const citations: CitationSourceMetadata[] = [];
  for (const item of raw) {
    if (!isObjectRecord(item)) continue;
    const citationId = typeof item.citation_id === "string" ? item.citation_id : "";
    const chunkId = typeof item.chunk_id === "string" ? item.chunk_id : "";
    const documentId = typeof item.document_id === "string" ? item.document_id : "";
    const excerpt = typeof item.excerpt === "string" ? item.excerpt : "";
    if (!citationId || !chunkId || !documentId || !excerpt) continue;

    const retrievalSources = Array.isArray(item.retrieval_sources)
      ? item.retrieval_sources.filter((src): src is string => typeof src === "string")
      : [];
    const authors = Array.isArray(item.authors)
      ? item.authors.filter((a): a is string => typeof a === "string")
      : null;

    citations.push({
      citation_id: citationId,
      chunk_id: chunkId,
      document_id: documentId,
      document_title: typeof item.document_title === "string" ? item.document_title : null,
      original_filename:
        typeof item.original_filename === "string" ? item.original_filename : null,
      authors,
      publication_year:
        typeof item.publication_year === "number" ? item.publication_year : null,
      page_number: typeof item.page_number === "number" ? item.page_number : 1,
      section_name: typeof item.section_name === "string" ? item.section_name : null,
      chunk_index: typeof item.chunk_index === "number" ? item.chunk_index : 0,
      excerpt,
      retrieval_sources: retrievalSources,
      dense_score: typeof item.dense_score === "number" ? item.dense_score : null,
      bm25_score: typeof item.bm25_score === "number" ? item.bm25_score : null,
      rrf_score: typeof item.rrf_score === "number" ? item.rrf_score : null,
      // Strict guardrail: never mark a citation verified unless the backend returned verified === true.
      verified: item.verified === true,
    });
  }
  return citations;
}

function asOptionalString(value: unknown): string | undefined {
  return typeof value === "string" ? value : undefined;
}

function asOptionalNumber(value: unknown): number | undefined {
  return typeof value === "number" && Number.isFinite(value) ? value : undefined;
}

function asOptionalStrategy(value: unknown): RetrievalStrategy | undefined {
  return value === "hybrid" || value === "bm25" || value === "dense" ? value : undefined;
}

function extractTelemetrySummary(meta: PersistedRagMetadata | null | undefined): Partial<RagMetadataSummary> | null {
  if (!meta || !isObjectRecord(meta)) return null;
  if (
    meta.retrieval_strategy === undefined &&
    meta.generation_model === undefined &&
    meta.retrieval_latency_ms === undefined
  ) {
    return null;
  }
  return {
    retrieval_strategy: asOptionalStrategy(meta.retrieval_strategy),
    embedding_model: asOptionalString(meta.embedding_model),
    generation_model: asOptionalString(meta.generation_model),
    qa_prompt_version: asOptionalString(meta.qa_prompt_version),
    rewritten_query: asOptionalString(meta.rewritten_query) ?? null,
    retrieval_latency_ms: asOptionalNumber(meta.retrieval_latency_ms),
    generation_latency_ms: asOptionalNumber(meta.generation_latency_ms),
    retrieved_chunks_count: asOptionalNumber(meta.retrieved_chunks_count),
    hydrated_chunks_count: asOptionalNumber(meta.hydrated_chunks_count),
    context_chunks_used: asOptionalNumber(meta.context_chunks_used),
    total_tokens: asOptionalNumber(meta.total_tokens),
  };
}

/**
 * Normalize an assistant message whether hydrated from conversation history (`MessageResponse`)
 * or paired directly with a live `ChatTurnResponse`.
 */
export function normalizeAssistantMessage(
  message: MessageResponse,
  liveTurn?: ChatTurnResponse | null
): NormalizedAssistantView {
  if (liveTurn && liveTurn.assistant_message.id === message.id) {
    return {
      abstained: liveTurn.answer.abstained,
      abstentionReason: liveTurn.answer.abstention_reason,
      grounded: liveTurn.answer.grounded,
      directEvidence: liveTurn.answer.answer_sections.direct_evidence,
      explanation: liveTurn.answer.answer_sections.explanation,
      conflictsOrGaps: liveTurn.answer.answer_sections.conflicts_or_gaps,
      citations: liveTurn.answer.citations,
      telemetry: liveTurn.telemetry,
    };
  }

  const meta = message.rag_metadata_json ?? {};
  const abstained = Boolean(message.abstained);
  const abstentionReason = abstained
    ? (typeof meta.abstention_reason === "string" && meta.abstention_reason.trim().length > 0
        ? meta.abstention_reason
        : message.content)
    : null;
  const sections = sanitizeAnswerSections(
    meta.answer_sections,
    abstained ? "" : message.content
  );
  const citations = sanitizeCitations(message.citations_json);

  return {
    abstained,
    abstentionReason,
    grounded: abstained ? false : meta.grounded === true || citations.length > 0,
    directEvidence: abstained ? [] : sections.direct_evidence,
    explanation: abstained ? "" : sections.explanation,
    conflictsOrGaps: abstained ? null : sections.conflicts_or_gaps,
    citations: abstained ? [] : citations,
    telemetry: extractTelemetrySummary(meta),
  };
}

/**
 * Build a lookup map of citations by citation_id, exposing strictly verified status as-is.
 */
export function indexCitationsById(
  citations: readonly CitationSourceMetadata[]
): Map<string, CitationSourceMetadata> {
  const map = new Map<string, CitationSourceMetadata>();
  for (const citation of citations) {
    map.set(citation.citation_id, citation);
  }
  return map;
}

/**
 * Only return true when the citation record explicitly has `verified === true`.
 */
export function isCitationVerified(citation: CitationSourceMetadata | undefined | null): boolean {
  return citation?.verified === true;
}

export function formatRetrievalStrategyLabel(strategy: RetrievalStrategy | undefined): string {
  switch (strategy) {
    case "hybrid":
      return "Hybrid (Dense + BM25 RRF)";
    case "bm25":
      return "BM25 Lexical";
    case "dense":
      return "Dense Vector";
    default:
      return "Hybrid";
  }
}

export function formatLatencyMs(ms: number | null | undefined): string {
  if (typeof ms !== "number" || !Number.isFinite(ms) || ms < 0) return "—";
  if (ms >= 1000) {
    return `${(ms / 1000).toFixed(2)}s`;
  }
  return `${Math.round(ms)}ms`;
}
