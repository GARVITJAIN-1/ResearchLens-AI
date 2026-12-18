"use client";

import {
  AlertCircle,
  BookOpen,
  Calendar,
  Check,
  Eye,
  FileText,
  Filter,
  GitCompareArrows,
  LayoutGrid,
  List,
  Loader2,
  MessageSquare,
  RefreshCw,
  Search,
  Sparkles,
  Trash2,
  X,
} from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";
import { DocumentDetailsModal } from "@/components/library/DocumentDetailsModal";
import { DocumentUploadDropzone } from "@/components/library/DocumentUploadDropzone";
import { StatusBadge } from "@/components/library/StatusBadge";
import { Badge } from "@/components/ui/Badge";
import { Card, CardContent } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { PageHeader } from "@/components/ui/PageHeader";
import {
  deleteDocument,
  generateDocumentEmbeddings,
  getEmbeddingModels,
  listDocuments,
  rebuildDocumentEmbeddings,
  reprocessDocument,
} from "@/lib/api";
import type { DocumentItem, ProcessingStatus } from "@/types/document";

const STATUS_OPTIONS: Array<{ label: string; value: ProcessingStatus | "" }> = [
  { label: "All Papers", value: "" },
  { label: "Ready", value: "COMPLETED" },
  { label: "Processing", value: "PROCESSING" },
  { label: "Uploading", value: "UPLOADED" },
  { label: "OCR Required", value: "NEEDS_OCR" },
  { label: "Failed", value: "FAILED" },
];

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function formatDate(iso: string): string {
  try {
    return new Date(iso).toLocaleDateString(undefined, {
      year: "numeric",
      month: "short",
      day: "numeric",
    });
  } catch {
    return iso;
  }
}

export default function ResearchLibraryPage() {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [totalCount, setTotalCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [actionNotice, setActionNotice] = useState<string | null>(null);

  const [selectedModelName, setSelectedModelName] = useState<string>("gemini-embedding-001");

  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<ProcessingStatus | "">("");
  const [viewMode, setViewMode] = useState<"grid" | "list">("grid");
  const [selectedDocumentId, setSelectedDocumentId] = useState<string | null>(null);
  const [selectedDocIds, setSelectedDocIds] = useState<string[]>([]);
  const [pendingDeleteDoc, setPendingDeleteDoc] = useState<DocumentItem | null>(null);
  const [busyDocumentId, setBusyDocumentId] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    getEmbeddingModels(controller.signal)
      .then((res) => {
        setSelectedModelName(res.default_model);
      })
      .catch(() => {
        // Ignore when offline
      });
    return () => controller.abort();
  }, []);

  const fetchDocuments = useCallback(
    async (silent = false) => {
      if (!silent) {
        setLoading(true);
        setError(null);
      }
      try {
        const res = await listDocuments({
          limit: 100,
          offset: 0,
          status: statusFilter,
          search: searchQuery.trim(),
        });
        setDocuments(res.items);
        setTotalCount(res.pagination.total);
      } catch (err) {
        if (!silent) {
          setError(err instanceof Error ? err.message : "Unable to load your library.");
        }
      } finally {
        if (!silent) {
          setLoading(false);
        }
      }
    },
    [statusFilter, searchQuery]
  );

  useEffect(() => {
    void fetchDocuments(false);
  }, [fetchDocuments]);

  const hasActiveProcessing = useMemo(
    () =>
      documents.some(
        (doc) =>
          doc.processing_status === "UPLOADED" ||
          doc.processing_status === "PROCESSING" ||
          doc.embedding_status === "PROCESSING"
      ),
    [documents]
  );

  useEffect(() => {
    if (!hasActiveProcessing) return;
    const interval = setInterval(() => {
      void fetchDocuments(true);
    }, 2500);
    return () => clearInterval(interval);
  }, [hasActiveProcessing, fetchDocuments]);

  const toggleDocSelection = useCallback((docId: string) => {
    setSelectedDocIds((prev) =>
      prev.includes(docId) ? prev.filter((id) => id !== docId) : [...prev, docId]
    );
  }, []);

  const selectAllReadyDocuments = useCallback(() => {
    const readyIds = documents
      .filter((doc) => doc.processing_status === "COMPLETED")
      .map((doc) => doc.id);
    setSelectedDocIds(readyIds);
  }, [documents]);

  const requestDeleteConfirmation = useCallback(
    async (documentId: string) => {
      const target = documents.find((doc) => doc.id === documentId) ?? null;
      if (target) {
        setPendingDeleteDoc(target);
      }
    },
    [documents]
  );

  const handleConfirmDelete = async () => {
    if (!pendingDeleteDoc) return;
    const documentId = pendingDeleteDoc.id;
    const displayName = pendingDeleteDoc.title || pendingDeleteDoc.original_filename;
    setActionError(null);
    setActionNotice(null);
    setBusyDocumentId(documentId);
    try {
      await deleteDocument(documentId);
      setPendingDeleteDoc(null);
      if (selectedDocumentId === documentId) {
        setSelectedDocumentId(null);
      }
      setSelectedDocIds((prev) => prev.filter((id) => id !== documentId));
      setActionNotice(`Removed "${displayName}" from your library.`);
      await fetchDocuments(true);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Failed to delete paper.");
    } finally {
      setBusyDocumentId(null);
    }
  };

  const handleReprocess = async (documentId: string) => {
    setActionError(null);
    setActionNotice(null);
    setBusyDocumentId(documentId);
    try {
      await reprocessDocument(documentId);
      await fetchDocuments(true);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Failed to reprocess paper.");
    } finally {
      setBusyDocumentId(null);
    }
  };

  const handlePrepareForSearch = async (documentId: string, isRebuild: boolean) => {
    setActionError(null);
    setActionNotice(null);
    setBusyDocumentId(documentId);
    try {
      await (isRebuild
        ? rebuildDocumentEmbeddings(documentId, selectedModelName)
        : generateDocumentEmbeddings(documentId, selectedModelName));
      setActionNotice("Paper is now ready for AI Assistant and Comparison.");
      await fetchDocuments(true);
    } catch (err) {
      setActionError(
        err instanceof Error ? err.message : "Could not prepare paper for search."
      );
      await fetchDocuments(true);
    } finally {
      setBusyDocumentId(null);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="My Library"
        description="Upload your PDF papers, check processing status, and select studies to explore or compare."
        actions={
          <button
            type="button"
            onClick={() => void fetchDocuments(false)}
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-xs font-medium text-slate-700 shadow-sm transition-colors hover:bg-slate-50 disabled:opacity-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
            Refresh ({totalCount})
          </button>
        }
      />

      <DocumentUploadDropzone onUploadComplete={() => void fetchDocuments(true)} />

      {/* Search & Filter Toolbar */}
      <Card className="p-4">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search papers by title or author..."
              aria-label="Search papers"
              className="w-full rounded-lg border border-slate-200 bg-slate-50 py-2 pl-9 pr-3 text-xs text-slate-900 placeholder:text-slate-400 focus:border-indigo-500 focus:bg-white focus:outline-none"
            />
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <div className="flex items-center gap-1.5">
              <Filter className="h-3.5 w-3.5 text-slate-400" />
              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value as ProcessingStatus | "")}
                aria-label="Filter by paper status"
                className="rounded-lg border border-slate-200 bg-white px-2.5 py-2 text-xs text-slate-700 focus:border-indigo-500 focus:outline-none"
              >
                {STATUS_OPTIONS.map((opt) => (
                  <option key={opt.label} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5">
              <button
                type="button"
                onClick={() => setViewMode("grid")}
                aria-label="Grid view"
                className={`rounded-md p-1.5 transition-colors ${
                  viewMode === "grid"
                    ? "bg-white text-indigo-600 shadow-sm"
                    : "text-slate-500 hover:text-slate-800"
                }`}
              >
                <LayoutGrid className="h-3.5 w-3.5" />
              </button>
              <button
                type="button"
                onClick={() => setViewMode("list")}
                aria-label="List view"
                className={`rounded-md p-1.5 transition-colors ${
                  viewMode === "list"
                    ? "bg-white text-indigo-600 shadow-sm"
                    : "text-slate-500 hover:text-slate-800"
                }`}
              >
                <List className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
        </div>
      </Card>

      {actionNotice ? (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-3.5 text-xs text-emerald-800">
          {actionNotice}
        </div>
      ) : null}

      {actionError ? (
        <div className="flex items-start gap-2.5 rounded-lg border border-rose-200 bg-rose-50 p-3.5 text-xs text-rose-800">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
          <span>{actionError}</span>
        </div>
      ) : null}

      <Card>
        <CardContent>
          {documents.length > 0 ? (
            <div className="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-200 bg-slate-50/80 px-3.5 py-2.5">
              <div className="flex flex-wrap items-center gap-2 text-xs text-slate-600">
                <span className="font-medium text-slate-900">
                  {selectedDocIds.length > 0
                    ? `${selectedDocIds.length} paper${selectedDocIds.length === 1 ? "" : "s"} selected`
                    : "Select papers to ask questions or compare studies"}
                </span>
                <button
                  type="button"
                  onClick={selectAllReadyDocuments}
                  className="rounded-md border border-slate-200 bg-white px-2 py-0.5 text-[11px] font-medium text-slate-700 hover:bg-slate-50"
                >
                  Select Ready
                </button>
                {selectedDocIds.length > 0 ? (
                  <button
                    type="button"
                    onClick={() => setSelectedDocIds([])}
                    className="rounded-md px-2 py-0.5 text-[11px] text-slate-500 hover:text-slate-800"
                  >
                    Clear
                  </button>
                ) : null}
              </div>

              {selectedDocIds.length > 0 ? (
                <div className="flex flex-wrap items-center gap-2">
                  {selectedDocIds.length === 2 ? (
                    <Link
                      href={`/compare?p1=${encodeURIComponent(selectedDocIds[0])}&p2=${encodeURIComponent(selectedDocIds[1])}`}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-xs font-semibold text-indigo-700 transition-colors hover:bg-indigo-100"
                    >
                      <GitCompareArrows className="h-3.5 w-3.5" />
                      Compare Selected (2)
                    </Link>
                  ) : null}
                  <Link
                    href={`/chat?docs=${encodeURIComponent(selectedDocIds.join(","))}`}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white transition-colors hover:bg-indigo-700"
                  >
                    <MessageSquare className="h-3.5 w-3.5" />
                    Ask AI Assistant ({selectedDocIds.length})
                  </Link>
                </div>
              ) : null}
            </div>
          ) : null}

          {loading ? (
            <div className="flex items-center justify-center py-14 text-sm text-slate-500">
              <Loader2 className="mr-2 h-4 w-4 animate-spin text-indigo-600" />
              Loading your papers...
            </div>
          ) : error ? (
            <div className="flex items-start gap-2.5 rounded-lg border border-rose-200 bg-rose-50 p-4 text-xs text-rose-800">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
              <div>
                <p className="font-semibold">Unable to load My Library</p>
                <p className="mt-0.5 text-rose-700">{error}</p>
              </div>
            </div>
          ) : documents.length === 0 ? (
            <EmptyState
              icon={BookOpen}
              title={
                searchQuery.trim() || statusFilter
                  ? "No matching papers found"
                  : "Your library is empty"
              }
              description={
                searchQuery.trim() || statusFilter
                  ? "Try clearing your search or choosing a different status filter."
                  : "Drag and drop PDF research papers above to get started."
              }
            />
          ) : viewMode === "grid" ? (
            <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
              {documents.map((doc) => {
                const isBusy =
                  busyDocumentId === doc.id ||
                  doc.processing_status === "PROCESSING" ||
                  doc.embedding_status === "PROCESSING";
                const needsPrep =
                  doc.processing_status === "COMPLETED" &&
                  doc.embedding_status !== "COMPLETED" &&
                  doc.total_chunks > 0;
                const isSelected = selectedDocIds.includes(doc.id);

                return (
                  <div
                    key={doc.id}
                    className={`flex flex-col justify-between rounded-xl border p-4 transition-colors ${
                      isSelected
                        ? "border-indigo-400 bg-indigo-50/40"
                        : "border-slate-200 bg-white hover:border-slate-300"
                    }`}
                  >
                    <div className="space-y-3">
                      <div className="flex items-center justify-between gap-2">
                        <div className="flex items-center gap-2">
                          <button
                            type="button"
                            role="checkbox"
                            aria-checked={isSelected}
                            aria-label={`Select ${doc.title || doc.original_filename}`}
                            onClick={() => toggleDocSelection(doc.id)}
                            className={`flex h-4 w-4 items-center justify-center rounded border transition-colors ${
                              isSelected
                                ? "border-indigo-600 bg-indigo-600 text-white"
                                : "border-slate-300 bg-white text-transparent hover:border-slate-400"
                            }`}
                          >
                            <Check className="h-3 w-3 stroke-[3]" />
                          </button>
                          <StatusBadge
                            status={doc.processing_status}
                            embeddingStatus={doc.embedding_status}
                          />
                        </div>
                        <span className="text-[11px] text-slate-400">
                          {formatBytes(doc.file_size)}
                        </span>
                      </div>

                      <div>
                        <h3 className="line-clamp-2 text-sm font-semibold text-slate-900">
                          {doc.title || doc.original_filename}
                        </h3>
                        <p className="mt-1 truncate text-xs text-slate-500">
                          {doc.authors && doc.authors.length > 0
                            ? doc.authors.join(", ")
                            : doc.original_filename}
                        </p>
                      </div>

                      {doc.processing_error ? (
                        <p className="rounded-md border border-amber-200 bg-amber-50 px-2.5 py-1.5 text-[11px] text-amber-800">
                          {doc.processing_error}
                        </p>
                      ) : null}

                      {doc.embedding_error ? (
                        <p className="rounded-md border border-rose-200 bg-rose-50 px-2.5 py-1.5 text-[11px] text-rose-800">
                          {doc.embedding_error}
                        </p>
                      ) : null}
                    </div>

                    <div className="mt-4 space-y-3 border-t border-slate-100 pt-3">
                      <div className="flex flex-wrap items-center gap-3 text-[11px] text-slate-500">
                        <span className="flex items-center gap-1">
                          <FileText className="h-3 w-3 text-indigo-600" />
                          {doc.total_pages} pages
                        </span>
                        <span className="flex items-center gap-1">
                          <Calendar className="h-3 w-3 text-slate-400" />
                          {doc.publication_year ?? formatDate(doc.created_at)}
                        </span>
                      </div>

                      <div className="flex flex-wrap items-center gap-2">
                        {needsPrep ? (
                          <button
                            type="button"
                            disabled={isBusy}
                            onClick={() => void handlePrepareForSearch(doc.id, false)}
                            className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-lg bg-indigo-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-40"
                          >
                            <Sparkles className="h-3.5 w-3.5" />
                            Prepare for AI
                          </button>
                        ) : (
                          <Link
                            href={`/chat?docs=${encodeURIComponent(doc.id)}`}
                            className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-lg bg-indigo-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700"
                          >
                            <MessageSquare className="h-3.5 w-3.5" />
                            Ask AI
                          </Link>
                        )}
                        <button
                          type="button"
                          onClick={() => setSelectedDocumentId(doc.id)}
                          className="inline-flex items-center justify-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                        >
                          <Eye className="h-3.5 w-3.5 text-slate-500" />
                          Details
                        </button>
                        <button
                          type="button"
                          disabled={isBusy}
                          onClick={() => void requestDeleteConfirmation(doc.id)}
                          aria-label={`Delete ${doc.title || doc.original_filename}`}
                          title="Delete paper"
                          className="rounded-lg border border-slate-200 bg-white p-1.5 text-rose-600 hover:border-rose-200 hover:bg-rose-50 disabled:opacity-40"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                    <th className="w-8 py-3 pr-2">
                      <span className="sr-only">Select</span>
                    </th>
                    <th className="py-3 pr-4">Paper</th>
                    <th className="px-3 py-3">Status</th>
                    <th className="px-3 py-3">Year</th>
                    <th className="px-3 py-3">Pages</th>
                    <th className="py-3 pl-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {documents.map((doc) => {
                    const isBusy =
                      busyDocumentId === doc.id ||
                      doc.processing_status === "PROCESSING" ||
                      doc.embedding_status === "PROCESSING";
                    const needsPrep =
                      doc.processing_status === "COMPLETED" &&
                      doc.embedding_status !== "COMPLETED" &&
                      doc.total_chunks > 0;
                    const isSelected = selectedDocIds.includes(doc.id);

                    return (
                      <tr
                        key={doc.id}
                        className={isSelected ? "bg-indigo-50/40" : "hover:bg-slate-50/80"}
                      >
                        <td className="py-3.5 pr-2">
                          <button
                            type="button"
                            role="checkbox"
                            aria-checked={isSelected}
                            aria-label={`Select ${doc.title || doc.original_filename}`}
                            onClick={() => toggleDocSelection(doc.id)}
                            className={`flex h-4 w-4 items-center justify-center rounded border transition-colors ${
                              isSelected
                                ? "border-indigo-600 bg-indigo-600 text-white"
                                : "border-slate-300 bg-white text-transparent hover:border-slate-400"
                            }`}
                          >
                            <Check className="h-3 w-3 stroke-[3]" />
                          </button>
                        </td>
                        <td className="max-w-sm py-3.5 pr-4">
                          <p className="truncate font-medium text-slate-900">
                            {doc.title || doc.original_filename}
                          </p>
                          <p className="mt-0.5 truncate text-[11px] text-slate-500">
                            {doc.authors && doc.authors.length > 0
                              ? doc.authors.join(", ")
                              : doc.original_filename}
                          </p>
                        </td>
                        <td className="px-3 py-3.5">
                          <StatusBadge
                            status={doc.processing_status}
                            embeddingStatus={doc.embedding_status}
                          />
                        </td>
                        <td className="px-3 py-3.5 text-slate-600">
                          {doc.publication_year ?? "—"}
                        </td>
                        <td className="px-3 py-3.5 text-slate-600">{doc.total_pages}</td>
                        <td className="py-3.5 pl-3 text-right">
                          <div className="inline-flex items-center gap-1.5">
                            {needsPrep ? (
                              <button
                                type="button"
                                disabled={isBusy}
                                onClick={() => void handlePrepareForSearch(doc.id, false)}
                                className="rounded-md bg-indigo-600 px-2.5 py-1 font-semibold text-white hover:bg-indigo-700 disabled:opacity-40"
                              >
                                Prepare
                              </button>
                            ) : (
                              <Link
                                href={`/chat?docs=${encodeURIComponent(doc.id)}`}
                                className="rounded-md bg-indigo-600 px-2.5 py-1 font-semibold text-white hover:bg-indigo-700"
                              >
                                Ask AI
                              </Link>
                            )}
                            <button
                              type="button"
                              onClick={() => setSelectedDocumentId(doc.id)}
                              className="rounded-md border border-slate-200 bg-white px-2.5 py-1 font-medium text-slate-700 hover:bg-slate-50"
                            >
                              Details
                            </button>
                            <button
                              type="button"
                              disabled={isBusy}
                              onClick={() => void requestDeleteConfirmation(doc.id)}
                              aria-label={`Delete ${doc.title || doc.original_filename}`}
                              className="rounded-md border border-slate-200 bg-white p-1.5 text-rose-600 hover:bg-rose-50 disabled:opacity-40"
                            >
                              <Trash2 className="h-3.5 w-3.5" />
                            </button>
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      {documents.length > 0 ? (
        <div className="flex items-center justify-between text-xs text-slate-500">
          <span>
            Showing {documents.length} of {totalCount} paper(s)
          </span>
          <Badge tone="neutral">Cloud Library</Badge>
        </div>
      ) : null}

      <DocumentDetailsModal
        documentId={selectedDocumentId}
        selectedModelName={selectedModelName}
        onClose={() => setSelectedDocumentId(null)}
        onReprocess={handleReprocess}
        onEmbed={handlePrepareForSearch}
        onDelete={requestDeleteConfirmation}
      />

      {pendingDeleteDoc ? (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="delete-document-title"
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-sm"
        >
          <div className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-5 shadow-xl">
            <div className="flex items-start justify-between gap-3">
              <div>
                <h2
                  id="delete-document-title"
                  className="text-sm font-semibold text-slate-900"
                >
                  Remove paper from library?
                </h2>
                <p className="mt-1 text-xs text-slate-500">
                  This permanently deletes the PDF and removes it from future AI conversations and
                  comparisons.
                </p>
              </div>
              <button
                type="button"
                aria-label="Close confirmation dialog"
                onClick={() => setPendingDeleteDoc(null)}
                disabled={busyDocumentId === pendingDeleteDoc.id}
                className="rounded-md p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700 disabled:opacity-40"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="mt-4 rounded-lg border border-rose-200 bg-rose-50/70 p-3 text-xs">
              <p className="font-medium text-slate-900">
                {pendingDeleteDoc.title || pendingDeleteDoc.original_filename}
              </p>
              <p className="mt-1 text-slate-600">
                {pendingDeleteDoc.original_filename} • {pendingDeleteDoc.total_pages} pages
              </p>
            </div>

            <div className="mt-5 flex items-center justify-end gap-2.5">
              <button
                type="button"
                onClick={() => setPendingDeleteDoc(null)}
                disabled={busyDocumentId === pendingDeleteDoc.id}
                className="rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={() => void handleConfirmDelete()}
                disabled={busyDocumentId === pendingDeleteDoc.id}
                className="inline-flex items-center gap-1.5 rounded-lg bg-rose-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-rose-700 disabled:opacity-50"
              >
                {busyDocumentId === pendingDeleteDoc.id ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Trash2 className="h-3.5 w-3.5" />
                )}
                Delete Paper
              </button>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
