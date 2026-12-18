import assert from "node:assert/strict";
import test from "node:test";
import {
  ApiError,
  comparePapers,
  createConversation,
  deleteConversation,
  fetchAnalyticsOverview,
  sendConversationMessage,
  updateConversation,
} from "../api";
import {
  deriveInitialScope,
  formatLatencyMs,
  formatRetrievalStrategyLabel,
  isCitationVerified,
  normalizeAssistantMessage,
  resolveTurnDocumentIds,
  sanitizeCitations,
} from "../chatUtils";
import type {
  ChatTurnResponse,
  CitationSourceMetadata,
  MessageResponse,
} from "../../types/chat";

function makeCitation(
  overrides: Partial<CitationSourceMetadata> = {}
): CitationSourceMetadata {
  return {
    citation_id: "C1",
    chunk_id: "11111111-1111-4111-8111-111111111111",
    document_id: "22222222-2222-4222-8222-222222222222",
    document_title: "SWaT Anomaly Detection Paper",
    original_filename: "swat.pdf",
    authors: ["Author A"],
    publication_year: 2024,
    page_number: 7,
    section_name: "Methodology",
    chunk_index: 12,
    excerpt: "The binary detector outputs b_i(t) in {0, 1}.",
    retrieval_sources: ["hybrid", "bm25"],
    dense_score: 0.72,
    bm25_score: 14.5,
    rrf_score: 0.031,
    verified: true,
    ...overrides,
  };
}

test("resolveTurnDocumentIds preserves null vs explicit [] vs deduplicated IDs", () => {
  assert.equal(resolveTurnDocumentIds("library", ["doc-1"]), null);
  assert.deepEqual(resolveTurnDocumentIds("empty", ["doc-1", "doc-2"]), []);
  assert.deepEqual(resolveTurnDocumentIds("selected", []), []);
  assert.deepEqual(
    resolveTurnDocumentIds("selected", ["doc-1", "doc-2", "doc-1", "  "]),
    ["doc-1", "doc-2"]
  );
});

test("deriveInitialScope respects URL docs param before conversation scope", () => {
  assert.deepEqual(deriveInitialScope(["doc-a"], "doc-b,doc-c,doc-b"), {
    mode: "selected",
    selectedIds: ["doc-b", "doc-c"],
  });
  assert.deepEqual(deriveInitialScope(["doc-a"], null), {
    mode: "selected",
    selectedIds: ["doc-a"],
  });
  assert.deepEqual(deriveInitialScope([], null), {
    mode: "library",
    selectedIds: [],
  });
});

test("sanitizeCitations and isCitationVerified enforce verified === true", () => {
  const verifiedCitation = makeCitation({ citation_id: "C1", verified: true });
  const unverifiedCitation = makeCitation({ citation_id: "C2", verified: false });

  const sanitized = sanitizeCitations([
    verifiedCitation,
    unverifiedCitation,
    { citation_id: "broken" },
  ]);

  assert.equal(sanitized.length, 2);
  assert.equal(isCitationVerified(sanitized[0]), true);
  assert.equal(isCitationVerified(sanitized[1]), false);
  assert.equal(isCitationVerified(null), false);
});

test("normalizeAssistantMessage hydrates persisted grounded answer and abstention", () => {
  const groundedMsg: MessageResponse = {
    id: "msg-1",
    conversation_id: "conv-1",
    role: "assistant",
    content: "Synthesized explanation text.",
    citations_json: [makeCitation()],
    abstained: false,
    rag_metadata_json: {
      grounded: true,
      retrieval_strategy: "hybrid",
      generation_model: "gemini-2.5-flash",
      retrieval_latency_ms: 120,
      generation_latency_ms: 850,
      context_chunks_used: 4,
      total_tokens: 540,
      answer_sections: {
        direct_evidence: [
          { statement: "Detector outputs binary labels.", citation_ids: ["C1"] },
        ],
        explanation: "Synthesized explanation text.",
        conflicts_or_gaps: null,
      },
    },
    created_at: "2026-12-18T10:00:00Z",
    updated_at: "2026-12-18T10:00:00Z",
  };

  const normalizedGrounded = normalizeAssistantMessage(groundedMsg);
  assert.equal(normalizedGrounded.abstained, false);
  assert.equal(normalizedGrounded.grounded, true);
  assert.equal(normalizedGrounded.directEvidence.length, 1);
  assert.equal(normalizedGrounded.citations[0].excerpt, "The binary detector outputs b_i(t) in {0, 1}.");
  assert.equal(normalizedGrounded.telemetry?.retrieval_strategy, "hybrid");

  const abstainedMsg: MessageResponse = {
    ...groundedMsg,
    id: "msg-2",
    abstained: true,
    content: "No supporting evidence found in scope.",
    citations_json: [makeCitation()],
    rag_metadata_json: {
      grounded: false,
      abstention_reason: "No chunks retrieved within explicit empty document scope.",
    },
  };

  const normalizedAbstained = normalizeAssistantMessage(abstainedMsg);
  assert.equal(normalizedAbstained.abstained, true);
  assert.equal(normalizedAbstained.grounded, false);
  assert.equal(
    normalizedAbstained.abstentionReason,
    "No chunks retrieved within explicit empty document scope."
  );
  assert.deepEqual(normalizedAbstained.citations, []);
});

test("normalizeAssistantMessage prefers paired liveTurn payload when message ID matches", () => {
  const citation = makeCitation({ citation_id: "C3", page_number: 13 });
  const assistantMessage: MessageResponse = {
    id: "msg-live",
    conversation_id: "conv-1",
    role: "assistant",
    content: "Live explanation",
    citations_json: [citation],
    abstained: false,
    rag_metadata_json: {},
    created_at: "2026-12-18T10:00:00Z",
    updated_at: "2026-12-18T10:00:00Z",
  };
  const liveTurn: ChatTurnResponse = {
    conversation_id: "conv-1",
    user_message: { ...assistantMessage, id: "msg-u", role: "user", content: "Question?" },
    assistant_message: assistantMessage,
    answer: {
      abstained: false,
      abstention_reason: null,
      grounded: true,
      answer_sections: {
        direct_evidence: [{ statement: "Table 4 shows AUC 0.9725.", citation_ids: ["C3"] }],
        explanation: "Live explanation",
        conflicts_or_gaps: "None noted",
      },
      citations: [citation],
    },
    telemetry: {
      retrieval_strategy: "bm25",
      embedding_model: "gemini-embedding-001",
      generation_model: "gemini-2.5-flash",
      qa_prompt_version: "v1",
      retrieval_latency_ms: 42,
      generation_latency_ms: 410,
      retrieved_chunks_count: 10,
      hydrated_chunks_count: 5,
      context_chunks_used: 5,
      context_chars_used: 2000,
      prompt_tokens: 300,
      output_tokens: 100,
      total_tokens: 400,
    },
  };

  const view = normalizeAssistantMessage(assistantMessage, liveTurn);
  assert.equal(view.telemetry?.retrieval_strategy, "bm25");
  assert.equal(view.conflictsOrGaps, "None noted");
  assert.equal(view.citations[0].page_number, 13);
});

test("formatting helpers render human-readable strategy and latency labels", () => {
  assert.equal(formatRetrievalStrategyLabel("hybrid"), "Hybrid (Dense + BM25 RRF)");
  assert.equal(formatRetrievalStrategyLabel("bm25"), "BM25 Lexical");
  assert.equal(formatLatencyMs(245.4), "245ms");
  assert.equal(formatLatencyMs(1350), "1.35s");
  assert.equal(formatLatencyMs(null), "—");
});

test("API client serializes explicit empty [] document_ids and maps structured ApiError", async () => {
  const originalFetch = globalThis.fetch;
  const capturedBodies: Array<Record<string, unknown>> = [];

  globalThis.fetch = (async (_input: string | URL | Request, init?: RequestInit) => {
    if (init?.body && typeof init.body === "string") {
      capturedBodies.push(JSON.parse(init.body) as Record<string, unknown>);
    }
    return new Response(
      JSON.stringify({
        conversation_id: "conv-1",
        user_message: {
          id: "u1",
          conversation_id: "conv-1",
          role: "user",
          content: "Q",
          citations_json: [],
          abstained: false,
          rag_metadata_json: {},
          created_at: "2026-12-18T10:00:00Z",
          updated_at: "2026-12-18T10:00:00Z",
        },
        assistant_message: {
          id: "a1",
          conversation_id: "conv-1",
          role: "assistant",
          content: "Abstained",
          citations_json: [],
          abstained: true,
          rag_metadata_json: {},
          created_at: "2026-12-18T10:00:00Z",
          updated_at: "2026-12-18T10:00:00Z",
        },
        answer: {
          abstained: true,
          abstention_reason: "Empty document scope",
          grounded: false,
          answer_sections: {
            direct_evidence: [],
            explanation: "",
            conflicts_or_gaps: null,
          },
          citations: [],
        },
        telemetry: {
          retrieval_strategy: "hybrid",
          embedding_model: "gemini-embedding-001",
          generation_model: "gemini-2.5-flash",
          qa_prompt_version: "v1",
          retrieval_latency_ms: 0,
          generation_latency_ms: 0,
          retrieved_chunks_count: 0,
          hydrated_chunks_count: 0,
          context_chunks_used: 0,
          context_chars_used: 0,
          prompt_tokens: 0,
          output_tokens: 0,
          total_tokens: 0,
        },
      }),
      { status: 200, headers: { "Content-Type": "application/json" } }
    );
  }) as typeof fetch;

  try {
    await sendConversationMessage("conv-1", {
      question: "Test empty scope",
      document_ids: [],
      retrieval_strategy: "hybrid",
    });
    assert.deepEqual(capturedBodies[0].document_ids, []);

    await sendConversationMessage("conv-1", {
      question: "Test library scope",
      document_ids: null,
    });
    assert.equal(capturedBodies[1].document_ids, null);

    await createConversation({ title: "Session 1", document_scope_ids: ["d1"] });
    assert.deepEqual(capturedBodies[2].document_scope_ids, ["d1"]);

    await updateConversation("conv-1", { title: "Renamed" });
    assert.equal(capturedBodies[3].title, "Renamed");

    await deleteConversation("conv-1");

    globalThis.fetch = (async () =>
      new Response(
        JSON.stringify({
          error: {
            code: "GEMINI_RATE_LIMIT_EXCEEDED",
            message: "Quota exhausted",
          },
        }),
        { status: 429, headers: { "Content-Type": "application/json" } }
      )) as typeof fetch;

    await assert.rejects(
      () =>
        sendConversationMessage("conv-1", {
          question: "Trigger 429",
          document_ids: null,
        }),
      (err: unknown) =>
        err instanceof ApiError &&
        err.status === 429 &&
        err.code === "GEMINI_RATE_LIMIT_EXCEEDED" &&
        err.message === "Quota exhausted"
    );
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test("comparePapers and fetchAnalyticsOverview serialize payloads and propagate ApiError", async () => {
  const originalFetch = globalThis.fetch;
  const requests: Array<{ url: string; method?: string; body?: string }> = [];

  globalThis.fetch = (async (input: string | URL | Request, init?: RequestInit) => {
    const url = typeof input === "string" ? input : input.toString();
    requests.push({
      url,
      method: init?.method,
      body: typeof init?.body === "string" ? init.body : undefined,
    });

    if (url.endsWith("/api/compare")) {
      return new Response(
        JSON.stringify({
          dimension: "methodology",
          dimension_label: "Methodology",
          query_used: "Methodology prompt",
          paper_1: {
            document_id: "doc-1",
            document_title: "Paper 1",
            original_filename: "p1.pdf",
            authors: null,
            publication_year: 2025,
            answer: {
              abstained: false,
              abstention_reason: null,
              grounded: true,
              answer_sections: {
                direct_evidence: [{ statement: "Claim 1", citation_ids: ["C1"] }],
                explanation: "Summary 1",
                conflicts_or_gaps: null,
              },
              citations: [makeCitation({ document_id: "doc-1" })],
            },
            telemetry: {
              retrieval_strategy: "hybrid",
              embedding_model: "gemini-embedding-001",
              generation_model: "gemini-3.5-flash-lite",
              qa_prompt_version: "v1",
              retrieval_latency_ms: 100,
              generation_latency_ms: 200,
              retrieved_chunks_count: 5,
              hydrated_chunks_count: 5,
              context_chunks_used: 3,
              context_chars_used: 900,
              prompt_tokens: 50,
              output_tokens: 30,
              total_tokens: 80,
            },
          },
          paper_2: {
            document_id: "doc-2",
            document_title: "Paper 2",
            original_filename: "p2.pdf",
            authors: null,
            publication_year: 2026,
            answer: {
              abstained: true,
              abstention_reason: "Insufficient evidence",
              grounded: false,
              answer_sections: { direct_evidence: [], explanation: "", conflicts_or_gaps: null },
              citations: [],
            },
            telemetry: {
              retrieval_strategy: "hybrid",
              embedding_model: "gemini-embedding-001",
              generation_model: "gemini-3.5-flash-lite",
              qa_prompt_version: "v1",
              retrieval_latency_ms: 0,
              generation_latency_ms: 0,
              retrieved_chunks_count: 0,
              hydrated_chunks_count: 0,
              context_chunks_used: 0,
              context_chars_used: 0,
              prompt_tokens: 0,
              output_tokens: 0,
              total_tokens: 0,
            },
          },
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      );
    }

    return new Response(
      JSON.stringify({
        generated_at: "2026-12-18T11:00:00Z",
        corpus: {
          total_documents: 5,
          completed_documents: 5,
          embedded_documents: 5,
          total_pages: 74,
          total_chunks: 181,
          actual_chunk_rows: 181,
          embedded_chunks: 181,
          processing_status_breakdown: { COMPLETED: 5 },
          embedding_status_breakdown: { COMPLETED: 5 },
          documents: [],
        },
        qdrant: {
          connected: true,
          connection_mode: "qdrant_cloud",
          error: null,
          total_vectors: 181,
          collections: [],
        },
        embedding_telemetry: {
          total_runs: 6,
          completed_runs: 5,
          failed_runs: 1,
          total_chunks_processed: 181,
          median_embedding_time_seconds: 12.45,
          recent_runs: [],
        },
        rag_telemetry: {
          total_conversations: 2,
          total_assistant_turns: 1,
          executed_retrieval_turns: 1,
          abstained_turns: 0,
          median_retrieval_latency_ms: 1400,
          p95_retrieval_latency_ms: 1400,
          median_generation_latency_ms: 900,
          total_tokens_used: 500,
          strategy_counts: { hybrid: 1 },
        },
        evaluation: {
          source_directory: "evaluation/results",
          benchmark_sha256: "E444EEFBE12B86D18EEAF3F486991CA50BA148B7DF3A3170B32F5B555A2A59F7",
          primary_eval_run: null,
          runs: [],
          sweep_configs: [],
          sweep_caution: null,
          error: null,
        },
      }),
      { status: 200, headers: { "Content-Type": "application/json" } }
    );
  }) as typeof fetch;

  try {
    const cmp = await comparePapers({
      paper_1_id: "doc-1",
      paper_2_id: "doc-2",
      dimension: "methodology",
      retrieval_strategy: "hybrid",
    });
    assert.equal(cmp.paper_1.answer.abstained, false);
    assert.equal(cmp.paper_2.answer.abstained, true);
    const parsedReq = JSON.parse(requests[0].body ?? "{}") as Record<string, unknown>;
    assert.equal(parsedReq.paper_1_id, "doc-1");
    assert.equal(parsedReq.dimension, "methodology");

    const analytics = await fetchAnalyticsOverview();
    assert.equal(analytics.corpus.total_documents, 5);
    assert.equal(analytics.corpus.total_chunks, 181);
    assert.equal(analytics.rag_telemetry.median_retrieval_latency_ms, 1400);

    globalThis.fetch = (async () =>
      new Response(
        JSON.stringify({ detail: "Backend analytics query error" }),
        { status: 503, headers: { "Content-Type": "application/json" } }
      )) as typeof fetch;

    await assert.rejects(
      () => fetchAnalyticsOverview(),
      (err: unknown) => err instanceof ApiError && err.status === 503
    );
  } finally {
    globalThis.fetch = originalFetch;
  }
});
