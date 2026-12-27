"use client";

import {
  CheckCircle2,
  ChevronDown,
  Database,
  Globe,
  RefreshCw,
  Server,
  SlidersHorizontal,
  XCircle,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Badge } from "@/components/ui/Badge";
import { Card, CardContent, CardHeader } from "@/components/ui/Card";
import { PageHeader } from "@/components/ui/PageHeader";
import { useHealthStatus } from "@/hooks/useHealthStatus";
import { deriveConnectionStatus } from "@/lib/healthUtils";
import {
  API_BASE_URL,
  getEmbeddingModels,
  getEmbeddingServiceStatus,
  getQdrantCollections,
} from "@/lib/api";
import type { RetrievalStrategy } from "@/types/chat";
import type {
  CollectionsListResponse,
  EmbeddingModelsResponse,
  EmbeddingServiceStatusResponse,
} from "@/types/embedding";

const STRATEGY_STORAGE_KEY = "researchlens_preferred_retrieval_strategy";

const SEARCH_MODES: Array<{
  value: RetrievalStrategy;
  label: string;
  description: string;
}> = [
  {
    value: "hybrid",
    label: "Balanced Search (Recommended)",
    description: "Combines semantic meaning and exact keyword matching for highest accuracy.",
  },
  {
    value: "bm25",
    label: "Exact Keyword Match (BM25)",
    description: "Best when looking up exact identifiers, sensor codes, or metric names.",
  },
  {
    value: "dense",
    label: "Semantic Meaning (Dense)",
    description: "Focuses purely on conceptual similarity across passages.",
  },
];

export default function SettingsPage() {
  const { health, loading, error, waking, refresh } = useHealthStatus();
  const connection = deriveConnectionStatus({ health, loading, error, waking });

  const [preferredStrategy, setPreferredStrategy] = useState<RetrievalStrategy>("hybrid");
  const [showDiagnostics, setShowDiagnostics] = useState(false);

  const [modelsData, setModelsData] = useState<EmbeddingModelsResponse | null>(null);
  const [embeddingStatus, setEmbeddingStatus] =
    useState<EmbeddingServiceStatusResponse | null>(null);
  const [collectionsData, setCollectionsData] =
    useState<CollectionsListResponse | null>(null);
  const [diagLoading, setDiagLoading] = useState(false);
  const [diagError, setDiagError] = useState<string | null>(null);

  useEffect(() => {
    const saved = window.localStorage.getItem(STRATEGY_STORAGE_KEY);
    if (saved === "hybrid" || saved === "bm25" || saved === "dense") {
      setPreferredStrategy(saved);
    }
  }, []);

  const handleChangeStrategy = (strategy: RetrievalStrategy) => {
    setPreferredStrategy(strategy);
    window.localStorage.setItem(STRATEGY_STORAGE_KEY, strategy);
  };

  const loadEmbeddingDiagnostics = useCallback(async (signal?: AbortSignal) => {
    setDiagLoading(true);
    setDiagError(null);
    try {
      const [modelsRes, statusRes, colsRes] = await Promise.all([
        getEmbeddingModels(signal),
        getEmbeddingServiceStatus(signal),
        getQdrantCollections(signal),
      ]);
      setModelsData(modelsRes);
      setEmbeddingStatus(statusRes);
      setCollectionsData(colsRes);
    } catch (err) {
      if ((err as Error).name === "AbortError") return;
      setDiagError(
        err instanceof Error ? err.message : "Unable to load system diagnostics."
      );
    } finally {
      setDiagLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!showDiagnostics) return;
    const controller = new AbortController();
    void loadEmbeddingDiagnostics(controller.signal);
    return () => controller.abort();
  }, [showDiagnostics, loadEmbeddingDiagnostics]);

  const handleRefreshAll = () => {
    refresh();
    if (showDiagnostics) {
      void loadEmbeddingDiagnostics();
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Settings"
        description="Manage your AI Assistant search preferences and check workspace connection status."
        actions={
          <button
            type="button"
            onClick={handleRefreshAll}
            disabled={loading || diagLoading}
            className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-xs font-medium text-slate-700 shadow-sm hover:bg-slate-50 disabled:opacity-50"
          >
            <RefreshCw
              className={`h-3.5 w-3.5 ${loading || diagLoading ? "animate-spin" : ""}`}
            />
            Check Connection
          </button>
        }
      />

      <section className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader
            title="Workspace Connection"
            description="Status of cloud library storage and AI services"
            action={
              <Badge tone={connection.badgeTone}>
                {connection.label}
              </Badge>
            }
          />
          <CardContent className="space-y-3 text-xs">
            <div className="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50 px-3.5 py-2.5">
              <span className="flex items-center gap-2 text-slate-500">
                <Server className="h-4 w-4 text-indigo-600" />
                Assistant Service
              </span>
              <span className="flex items-center gap-1.5 font-medium text-slate-900">
                {connection.kind === "online" ? (
                  <>
                    <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" /> Online
                  </>
                ) : connection.kind === "degraded" ? (
                  <>
                    <CheckCircle2 className="h-3.5 w-3.5 text-amber-500" /> Degraded (API reachable)
                  </>
                ) : connection.kind === "waking" ? (
                  <>
                    <RefreshCw className="h-3.5 w-3.5 animate-spin text-amber-500" /> Waking up backend...
                  </>
                ) : connection.kind === "connecting" ? (
                  <>
                    <RefreshCw className="h-3.5 w-3.5 animate-spin text-slate-400" /> Connecting...
                  </>
                ) : (
                  <>
                    <XCircle className="h-3.5 w-3.5 text-rose-500" /> Unavailable
                  </>
                )}
              </span>
            </div>

            <div className="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50 px-3.5 py-2.5">
              <span className="flex items-center gap-2 text-slate-500">
                <Database className="h-4 w-4 text-indigo-600" />
                Cloud Library
              </span>
              <span className="flex items-center gap-1.5 font-medium text-slate-900">
                {health?.database.connected ? (
                  <>
                    <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" /> Connected
                  </>
                ) : (
                  <>
                    <XCircle className="h-3.5 w-3.5 text-slate-400" /> Not connected
                  </>
                )}
              </span>
            </div>

            {connection.kind === "waking" ? (
              <div className="flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50 p-3 text-amber-800">
                <RefreshCw className="mt-0.5 h-4 w-4 shrink-0 animate-spin text-amber-600" />
                <p>
                  Backend is waking up from inactivity. This can take up to a minute on the
                  first visit; status will update automatically once ready.
                </p>
              </div>
            ) : connection.kind === "offline" && error ? (
              <div className="flex items-center justify-between gap-3 rounded-lg border border-rose-200 bg-rose-50 p-3 text-rose-800">
                <div className="flex items-start gap-2">
                  <XCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
                  <p>Could not reach the backend server ({error}).</p>
                </div>
                <button
                  type="button"
                  onClick={refresh}
                  className="shrink-0 rounded-md border border-rose-300 bg-white px-2.5 py-1 text-[11px] font-medium text-rose-700 hover:bg-rose-100"
                >
                  Retry
                </button>
              </div>
            ) : null}
          </CardContent>
        </Card>

        <Card>
          <CardHeader
            title="Advanced Search Preference"
            description="Optional retrieval mode used when asking questions in AI Assistant"
            action={
              <Badge tone="info">
                <SlidersHorizontal className="h-3 w-3" />
                Optional
              </Badge>
            }
          />
          <CardContent className="space-y-2.5">
            {SEARCH_MODES.map((mode) => {
              const selected = preferredStrategy === mode.value;
              return (
                <button
                  key={mode.value}
                  type="button"
                  onClick={() => handleChangeStrategy(mode.value)}
                  className={`w-full rounded-lg border p-3 text-left transition-colors ${
                    selected
                      ? "border-indigo-300 bg-indigo-50/70"
                      : "border-slate-200 bg-white hover:bg-slate-50"
                  }`}
                >
                  <p className="text-xs font-semibold text-slate-900">{mode.label}</p>
                  <p className="mt-0.5 text-[11px] text-slate-500">{mode.description}</p>
                </button>
              );
            })}
          </CardContent>
        </Card>
      </section>

      <Card>
        <div className="flex items-center justify-between px-5 py-4">
          <div>
            <h2 className="text-sm font-semibold text-slate-900">
              System Diagnostics (Developer View)
            </h2>
            <p className="mt-0.5 text-xs text-slate-500">
              Inspect backend endpoint, vector collections, and embedding model configuration.
            </p>
          </div>
          <button
            type="button"
            onClick={() => setShowDiagnostics((prev) => !prev)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            {showDiagnostics ? "Hide Details" : "Show Details"}
            <ChevronDown
              className={`h-3.5 w-3.5 transition-transform ${
                showDiagnostics ? "rotate-180" : ""
              }`}
            />
          </button>
        </div>

        {showDiagnostics ? (
          <CardContent className="space-y-4 border-t border-slate-100 text-xs">
            <div className="grid gap-3 sm:grid-cols-3">
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                <p className="flex items-center gap-1.5 text-slate-500">
                  <Globe className="h-3.5 w-3.5 text-indigo-600" />
                  API Base URL
                </p>
                <code className="mt-1 block truncate font-mono text-slate-900">
                  {API_BASE_URL}
                </code>
              </div>

              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                <p className="text-slate-500">Vector Store</p>
                <p className="mt-1 font-mono text-slate-900">
                  {embeddingStatus
                    ? `${embeddingStatus.qdrant_mode} (${embeddingStatus.total_embedded_vectors} vectors)`
                    : diagLoading
                      ? "Loading..."
                      : "Unavailable"}
                </p>
              </div>

              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                <p className="text-slate-500">Active Embedding Model</p>
                <p className="mt-1 font-mono text-slate-900">
                  {modelsData?.default_model ?? "gemini-embedding-001"}
                </p>
              </div>
            </div>

            {diagError ? (
              <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-amber-800">
                {diagError}
              </div>
            ) : null}

            {collectionsData && collectionsData.collections.length > 0 ? (
              <div className="space-y-2">
                <p className="font-semibold text-slate-700">Qdrant Collections</p>
                <div className="grid gap-2 sm:grid-cols-2">
                  {collectionsData.collections.map((col) => (
                    <div
                      key={col.collection_name}
                      className="flex items-center justify-between gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2"
                    >
                      <div className="min-w-0">
                        <p className="truncate font-mono text-[11px] font-medium text-slate-900">
                          {col.collection_name}
                        </p>
                        <p className="text-[10px] text-slate-500">
                          {col.vectors_count} vectors • {col.actual_dimension ?? col.expected_dimension}d
                        </p>
                      </div>
                      <Badge tone={col.status === "ready" ? "success" : "neutral"}>
                        {col.status}
                      </Badge>
                    </div>
                  ))}
                </div>
              </div>
            ) : null}
          </CardContent>
        ) : null}
      </Card>
    </div>
  );
}
