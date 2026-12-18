"use client";

import {
  AlertCircle,
  BookOpen,
  Calendar,
  ChevronLeft,
  ChevronRight,
  FileText,
  Loader2,
  RefreshCw,
  Sparkles,
  Trash2,
  Users,
  X,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { StatusBadge } from "@/components/library/StatusBadge";
import { Badge } from "@/components/ui/Badge";
import { getDocument, getDocumentChunks } from "@/lib/api";
import type { DocumentChunkItem, DocumentItem } from "@/types/document";

interface DocumentDetailsModalProps {
  documentId: string | null;
  selectedModelName: string;
  onClose: () => void;
  onReprocess: (documentId: string) => Promise<void>;
  onEmbed: (documentId: string, isRebuild: boolean) => Promise<void>;
  onDelete: (documentId: string) => Promise<void>;
}

const PASSAGES_PAGE_SIZE = 10;

export function DocumentDetailsModal({
  documentId,
  onClose,
  onReprocess,
  onEmbed,
  onDelete,
}: DocumentDetailsModalProps) {
  const [doc, setDoc] = useState<DocumentItem | null>(null);
  const [passages, setPassages] = useState<DocumentChunkItem[]>([]);
  const [passagesTotal, setPassagesTotal] = useState(0);
  const [passagesOffset, setPassagesOffset] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [actionBusy, setActionBusy] = useState(false);

  const loadDetails = useCallback(async (id: string, offset: number) => {
    setLoading(true);
    setError(null);
    try {
      const [docData, chunksData] = await Promise.all([
        getDocument(id),
        getDocumentChunks(id, { limit: PASSAGES_PAGE_SIZE, offset }),
      ]);
      setDoc(docData);
      setPassages(chunksData.items);
      setPassagesTotal(chunksData.pagination.total);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load paper details.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!documentId) {
      setDoc(null);
      setPassages([]);
      setPassagesOffset(0);
      return;
    }
    setPassagesOffset(0);
    void loadDetails(documentId, 0);
  }, [documentId, loadDetails]);

  useEffect(() => {
    if (!documentId) return;
    void loadDetails(documentId, passagesOffset);
  }, [documentId, passagesOffset, loadDetails]);

  if (!documentId) return null;

  const handleReprocessClick = async () => {
    if (!doc || actionBusy) return;
    setActionBusy(true);
    try {
      await onReprocess(doc.id);
      await loadDetails(doc.id, 0);
    } finally {
      setActionBusy(false);
    }
  };

  const handlePrepareForSearchClick = async () => {
    if (!doc || actionBusy) return;
    setActionBusy(true);
    try {
      const isRebuild = doc.embedding_status === "COMPLETED";
      await onEmbed(doc.id, isRebuild);
      await loadDetails(doc.id, passagesOffset);
    } finally {
      setActionBusy(false);
    }
  };

  const handleDeleteClick = async () => {
    if (!doc || actionBusy) return;
    setActionBusy(true);
    try {
      await onDelete(doc.id);
      onClose();
    } finally {
      setActionBusy(false);
    }
  };

  const needsAiPrep =
    doc?.processing_status === "COMPLETED" && doc.embedding_status !== "COMPLETED";

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Paper Details"
      className="fixed inset-0 z-50 flex justify-end bg-slate-900/40 backdrop-blur-sm"
    >
      <div className="flex h-full w-full max-w-2xl flex-col border-l border-slate-200 bg-white shadow-2xl">
        <div className="flex items-start justify-between gap-3 border-b border-slate-200 px-6 py-4">
          <div className="min-w-0">
            <p className="text-xs font-medium text-indigo-600">Paper Details</p>
            <h2 className="mt-0.5 truncate text-base font-semibold text-slate-900">
              {doc?.title || doc?.original_filename || "Loading paper..."}
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close document details"
            className="rounded-lg border border-slate-200 bg-white p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-900"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="flex-1 space-y-6 overflow-y-auto px-6 py-5">
          {loading && !doc ? (
            <div className="flex items-center justify-center py-16 text-sm text-slate-500">
              <Loader2 className="mr-2 h-4 w-4 animate-spin text-indigo-600" />
              Loading paper details...
            </div>
          ) : error ? (
            <div className="flex items-start gap-2.5 rounded-lg border border-rose-200 bg-rose-50 p-4 text-xs text-rose-800">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
              <span>{error}</span>
            </div>
          ) : doc ? (
            <>
              <div className="flex flex-wrap items-center justify-between gap-3">
                <StatusBadge
                  status={doc.processing_status}
                  embeddingStatus={doc.embedding_status}
                />
                <div className="flex flex-wrap items-center gap-2">
                  {needsAiPrep ? (
                    <button
                      type="button"
                      disabled={actionBusy}
                      onClick={handlePrepareForSearchClick}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
                    >
                      <Sparkles className="h-3.5 w-3.5" />
                      Prepare for AI Q&amp;A
                    </button>
                  ) : null}
                  <button
                    type="button"
                    disabled={actionBusy || doc.processing_status === "PROCESSING"}
                    onClick={handleReprocessClick}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
                  >
                    <RefreshCw className="h-3.5 w-3.5" />
                    Reprocess
                  </button>
                  <button
                    type="button"
                    disabled={actionBusy || doc.processing_status === "PROCESSING"}
                    onClick={handleDeleteClick}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs font-medium text-rose-700 hover:bg-rose-100 disabled:opacity-50"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    Delete
                  </button>
                </div>
              </div>

              {doc.processing_error ? (
                <div className="rounded-lg border border-amber-200 bg-amber-50 p-3.5 text-xs text-amber-800">
                  <p className="font-semibold">Processing Notice</p>
                  <p className="mt-1">{doc.processing_error}</p>
                </div>
              ) : null}

              {doc.embedding_error ? (
                <div className="rounded-lg border border-rose-200 bg-rose-50 p-3.5 text-xs text-rose-800">
                  <p className="font-semibold">Indexing Error</p>
                  <p className="mt-1">{doc.embedding_error}</p>
                </div>
              ) : null}

              <div className="grid gap-3 sm:grid-cols-2">
                <div className="rounded-lg border border-slate-200 bg-slate-50/70 p-3.5 text-xs">
                  <p className="flex items-center gap-1.5 font-medium text-slate-500">
                    <Users className="h-3.5 w-3.5 text-indigo-600" />
                    Authors
                  </p>
                  <p className="mt-1.5 text-slate-900">
                    {doc.authors && doc.authors.length > 0
                      ? doc.authors.join(", ")
                      : "Not detected"}
                  </p>
                </div>

                <div className="rounded-lg border border-slate-200 bg-slate-50/70 p-3.5 text-xs">
                  <p className="flex items-center gap-1.5 font-medium text-slate-500">
                    <Calendar className="h-3.5 w-3.5 text-indigo-600" />
                    Publication &amp; Length
                  </p>
                  <p className="mt-1.5 text-slate-900">
                    {doc.publication_year ?? "Year unknown"} • {doc.total_pages}{" "}
                    {doc.total_pages === 1 ? "page" : "pages"}
                  </p>
                </div>
              </div>

              <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4">
                <h3 className="flex items-center gap-2 text-xs font-semibold text-slate-900">
                  <BookOpen className="h-3.5 w-3.5 text-indigo-600" />
                  Abstract
                </h3>
                <p className="mt-2 text-xs leading-relaxed text-slate-600">
                  {doc.abstract || "No abstract section could be extracted from this PDF."}
                </p>
              </div>

              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <h3 className="flex items-center gap-2 text-xs font-semibold text-slate-900">
                    <FileText className="h-3.5 w-3.5 text-indigo-600" />
                    Extracted Passages ({passagesTotal})
                  </h3>
                  {passagesTotal > PASSAGES_PAGE_SIZE ? (
                    <div className="flex items-center gap-1.5 text-xs text-slate-500">
                      <button
                        type="button"
                        disabled={passagesOffset === 0}
                        onClick={() =>
                          setPassagesOffset((prev) => Math.max(0, prev - PASSAGES_PAGE_SIZE))
                        }
                        aria-label="Previous passages"
                        className="rounded border border-slate-200 p-1 hover:bg-slate-100 disabled:opacity-40"
                      >
                        <ChevronLeft className="h-3.5 w-3.5" />
                      </button>
                      <span>
                        {passagesOffset + 1}–
                        {Math.min(passagesOffset + PASSAGES_PAGE_SIZE, passagesTotal)}
                      </span>
                      <button
                        type="button"
                        disabled={passagesOffset + PASSAGES_PAGE_SIZE >= passagesTotal}
                        onClick={() => setPassagesOffset((prev) => prev + PASSAGES_PAGE_SIZE)}
                        aria-label="Next passages"
                        className="rounded border border-slate-200 p-1 hover:bg-slate-100 disabled:opacity-40"
                      >
                        <ChevronRight className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  ) : null}
                </div>

                {passages.length === 0 ? (
                  <p className="rounded-lg border border-dashed border-slate-200 p-4 text-center text-xs text-slate-500">
                    Passages will appear once text extraction finishes.
                  </p>
                ) : (
                  <div className="space-y-2.5">
                    {passages.map((passage) => (
                      <div
                        key={passage.id}
                        className="rounded-lg border border-slate-200 bg-slate-50/70 p-3.5"
                      >
                        <div className="mb-2 flex flex-wrap items-center gap-1.5">
                          <Badge tone="info">Page {passage.page_number}</Badge>
                          {passage.section_name ? (
                            <Badge tone="neutral">{passage.section_name}</Badge>
                          ) : null}
                        </div>
                        <p className="whitespace-pre-wrap text-xs leading-relaxed text-slate-700">
                          {passage.content}
                        </p>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </>
          ) : null}
        </div>
      </div>
    </div>
  );
}
