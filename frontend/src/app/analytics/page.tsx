"use client";

import {
  Activity,
  AlertCircle,
  BarChart3,
  CheckCircle2,
  FileCheck2,
  Gauge,
  Layers,
  Loader2,
  MessageSquareText,
  RefreshCw,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { StatusBadge } from "@/components/library/StatusBadge";
import { Badge } from "@/components/ui/Badge";
import { Card, CardContent, CardHeader } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { PageHeader } from "@/components/ui/PageHeader";
import { StatCard } from "@/components/ui/StatCard";
import { fetchAnalyticsOverview } from "@/lib/api";
import { formatLatencyMs } from "@/lib/chatUtils";
import type { AnalyticsOverviewResponse } from "@/types/analytics";
import type { EmbeddingStatus, ProcessingStatus } from "@/types/document";

function formatPct(value: number | null | undefined): string {
  if (typeof value !== "number" || !Number.isFinite(value)) return "—";
  return `${(value * 100).toFixed(1)}%`;
}

function formatScore(value: number | null | undefined): string {
  if (typeof value !== "number" || !Number.isFinite(value)) return "—";
  return value.toFixed(4);
}

function formatModeLabel(mode: string): string {
  switch (mode) {
    case "dense_baseline":
      return "Semantic Search Baseline";
    case "bm25_only":
      return "Keyword Search (BM25)";
    case "hybrid_rrf":
      return "Hybrid Search (Default)";
    default:
      return mode;
  }
}

export default function ResearchInsightsPage() {
  const [analytics, setAnalytics] = useState<AnalyticsOverviewResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadAnalytics = useCallback(async (signal?: AbortSignal) => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchAnalyticsOverview(signal);
      setAnalytics(data);
    } catch (err) {
      if ((err as Error).name !== "AbortError") {
        setError(
          err instanceof Error
            ? err.message
            : "Unable to load research insights right now."
        );
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void loadAnalytics(controller.signal);
    return () => controller.abort();
  }, [loadAnalytics]);

  const corpus = analytics?.corpus ?? null;
  const ragTelemetry = analytics?.rag_telemetry ?? null;
  const evaluation = analytics?.evaluation ?? null;
  const primaryEval = evaluation?.primary_eval_run ?? null;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Insights"
        description="Overview of your research library, recent Q&A activity, and retrieval benchmark results."
        actions={
          <button
            type="button"
            onClick={() => void loadAnalytics()}
            disabled={loading}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-xs font-medium text-slate-700 shadow-sm hover:bg-slate-50 disabled:opacity-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </button>
        }
      />

      {error ? (
        <div className="flex items-start justify-between gap-3 rounded-xl border border-rose-200 bg-rose-50 p-4 text-xs text-rose-800">
          <div className="flex items-start gap-2.5">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
            <div>
              <p className="font-semibold">Failed to load Insights</p>
              <p className="mt-0.5 text-rose-700">{error}</p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => void loadAnalytics()}
            className="rounded-lg border border-rose-300 bg-white px-3 py-1 font-medium text-rose-700 hover:bg-rose-50"
          >
            Retry
          </button>
        </div>
      ) : null}

      {loading && !analytics ? (
        <div className="flex items-center justify-center rounded-xl border border-slate-200 bg-white py-16 text-sm text-slate-500">
          <Loader2 className="mr-2.5 h-4 w-4 animate-spin text-indigo-600" />
          Loading insights...
        </div>
      ) : analytics && corpus && ragTelemetry && evaluation ? (
        <>
          <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <StatCard
              label="Total Papers"
              value={corpus.total_documents}
              helper={`${corpus.completed_documents} ready for Q&A`}
              icon={FileCheck2}
            />
            <StatCard
              label="Completed Papers"
              value={corpus.completed_documents}
              helper={`${corpus.embedded_documents} indexed for search`}
              icon={CheckCircle2}
            />
            <StatCard
              label="Total Pages"
              value={corpus.total_pages}
              helper="Across uploaded PDFs"
              icon={Layers}
            />
            <StatCard
              label="Benchmark Recall@5"
              value={
                primaryEval && primaryEval.recall_at_5 !== null
                  ? formatPct(primaryEval.recall_at_5)
                  : "—"
              }
              helper={
                primaryEval
                  ? `${formatModeLabel(primaryEval.retrieval_mode)} (${primaryEval.succeeded_questions} questions)`
                  : "No benchmark evaluations recorded"
              }
              icon={Gauge}
            />
          </section>

          <section className="grid gap-6 lg:grid-cols-2">
            <Card>
              <CardHeader
                title="Library Summary"
                description="Status of papers currently in your library"
              />
              <CardContent>
                {corpus.documents.length === 0 ? (
                  <EmptyState
                    compact
                    icon={BarChart3}
                    title="No papers uploaded yet"
                    description="Upload papers in My Library to see page counts and readiness here."
                  />
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead>
                        <tr className="border-b border-slate-200 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                          <th className="py-2 pr-3">Paper</th>
                          <th className="px-2 py-2 text-right">Year</th>
                          <th className="px-2 py-2 text-right">Pages</th>
                          <th className="px-2 py-2">Status</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {corpus.documents.map((doc) => (
                          <tr key={doc.id}>
                            <td className="max-w-[240px] py-2.5 pr-3">
                              <p className="truncate font-medium text-slate-900">
                                {doc.title || doc.original_filename}
                              </p>
                            </td>
                            <td className="px-2 py-2.5 text-right text-slate-500">
                              {doc.publication_year ?? "—"}
                            </td>
                            <td className="px-2 py-2.5 text-right font-mono text-slate-700">
                              {doc.total_pages}
                            </td>
                            <td className="px-2 py-2.5">
                              <StatusBadge
                                status={doc.processing_status as ProcessingStatus}
                                embeddingStatus={doc.embedding_status as EmbeddingStatus}
                              />
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader
                title="Recent Research Activity"
                description="Live Q&A activity from your AI Assistant sessions"
                action={
                  <Badge tone="neutral">
                    <MessageSquareText className="h-3 w-3" />
                    {ragTelemetry.total_conversations} Sessions
                  </Badge>
                }
              />
              <CardContent>
                {ragTelemetry.total_assistant_turns === 0 ? (
                  <EmptyState
                    compact
                    icon={Activity}
                    title="No Q&A activity recorded yet"
                    description="Ask questions in AI Assistant to measure live response times."
                  />
                ) : (
                  <div className="grid grid-cols-2 gap-3 text-xs">
                    <div className="rounded-lg border border-slate-200 bg-slate-50 p-3.5">
                      <p className="text-[11px] text-slate-500">Answered Queries</p>
                      <p className="mt-1 text-lg font-semibold text-slate-900">
                        {ragTelemetry.executed_retrieval_turns}
                      </p>
                      <p className="text-[11px] text-slate-500">
                        {ragTelemetry.abstained_turns} insufficient-evidence reply
                      </p>
                    </div>

                    <div className="rounded-lg border border-slate-200 bg-slate-50 p-3.5">
                      <p className="text-[11px] text-slate-500">Median Search Time</p>
                      <p className="mt-1 text-lg font-semibold text-slate-900">
                        {formatLatencyMs(ragTelemetry.median_retrieval_latency_ms)}
                      </p>
                      <p className="text-[11px] text-slate-500">Live assistant searches</p>
                    </div>

                    <div className="rounded-lg border border-slate-200 bg-slate-50 p-3.5">
                      <p className="text-[11px] text-slate-500">Median Answer Time</p>
                      <p className="mt-1 text-lg font-semibold text-slate-900">
                        {formatLatencyMs(ragTelemetry.median_generation_latency_ms)}
                      </p>
                      <p className="text-[11px] text-slate-500">Live assistant generation</p>
                    </div>

                    <div className="rounded-lg border border-slate-200 bg-slate-50 p-3.5">
                      <p className="text-[11px] text-slate-500">Conversations Saved</p>
                      <p className="mt-1 text-lg font-semibold text-slate-900">
                        {ragTelemetry.total_conversations}
                      </p>
                      <p className="text-[11px] text-slate-500">Persistent history</p>
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>
          </section>

          <Card>
            <CardHeader
              title="Retrieval Benchmark Evaluations"
              description="Historical benchmark results kept separate from live assistant activity"
            />
            <CardContent>
              {evaluation.runs.length === 0 ? (
                <EmptyState
                  compact
                  icon={Gauge}
                  title="No benchmark evaluations recorded"
                  description={
                    evaluation.error ||
                    "Evaluation reports will appear here once recorded in evaluation/results."
                  }
                />
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-slate-200 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                        <th className="py-2 pr-3">Search Method</th>
                        <th className="px-2 py-2 text-right">Questions</th>
                        <th className="px-2 py-2 text-right">Recall@5</th>
                        <th className="px-2 py-2 text-right">Recall@10</th>
                        <th className="px-2 py-2 text-right">MRR@10</th>
                        <th className="px-2 py-2 text-right">nDCG@10</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {evaluation.runs.map((run) => (
                        <tr key={run.filename}>
                          <td className="py-2.5 pr-3 font-medium text-slate-900">
                            {formatModeLabel(run.retrieval_mode)}
                          </td>
                          <td className="px-2 py-2.5 text-right font-mono text-slate-600">
                            {run.succeeded_questions}/{run.evaluated_questions}
                          </td>
                          <td className="px-2 py-2.5 text-right font-mono font-semibold text-indigo-700">
                            {formatPct(run.recall_at_5)}
                          </td>
                          <td className="px-2 py-2.5 text-right font-mono text-slate-700">
                            {formatPct(run.recall_at_10)}
                          </td>
                          <td className="px-2 py-2.5 text-right font-mono text-slate-700">
                            {formatScore(run.mrr_at_10)}
                          </td>
                          <td className="px-2 py-2.5 text-right font-mono text-slate-700">
                            {formatScore(run.ndcg_at_10)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </CardContent>
          </Card>
        </>
      ) : null}
    </div>
  );
}
