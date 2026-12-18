"use client";

import {
  AlertCircle,
  AlertTriangle,
  ArrowLeftRight,
  Calendar,
  CheckCircle2,
  FileSearch,
  FileText,
  GitCompareArrows,
  Loader2,
  PlusCircle,
  Search,
  ShieldAlert,
  X,
} from "lucide-react";
import { useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { CitationDrawer } from "@/components/chat/CitationDrawer";
import { StatusBadge } from "@/components/library/StatusBadge";
import { Badge } from "@/components/ui/Badge";
import { Card, CardContent, CardHeader } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { PageHeader } from "@/components/ui/PageHeader";
import { comparePapers, listDocuments } from "@/lib/api";
import { indexCitationsById, isCitationVerified } from "@/lib/chatUtils";
import type { CitationSourceMetadata } from "@/types/chat";
import type {
  ComparePaperResult,
  CompareResponse,
  ComparisonDimension,
} from "@/types/compare";
import type { DocumentItem } from "@/types/document";

const COMPARISON_DIMENSIONS: Array<{
  id: ComparisonDimension;
  label: string;
}> = [
  { id: "methodology", label: "Methodology" },
  { id: "datasets_benchmarks", label: "Datasets & Benchmarks" },
  { id: "key_findings", label: "Key Findings" },
  { id: "limitations", label: "Limitations" },
];

function buildComparisonCacheKey(
  paper1Id: string,
  paper2Id: string,
  dimension: ComparisonDimension
): string {
  return `${paper1Id}:${paper2Id}:${dimension}`;
}

function CompareResultColumn({
  slotNumber,
  paper,
  result,
  selectedCitationId,
  onSelectCitation,
}: {
  slotNumber: 1 | 2;
  paper: DocumentItem;
  result: ComparePaperResult;
  selectedCitationId: string | null;
  onSelectCitation: (citation: CitationSourceMetadata) => void;
}) {
  const { answer } = result;
  const citationMap = indexCitationsById(answer.citations);
  const displayTitle = paper.title || paper.original_filename;

  return (
    <div className="flex flex-col justify-between rounded-xl border border-slate-200 bg-slate-50/50 p-4 sm:p-5">
      <div className="space-y-4">
        <div className="flex flex-wrap items-start justify-between gap-2 border-b border-slate-200 pb-3">
          <div className="min-w-0">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-indigo-600">
              Paper {slotNumber}
            </span>
            <h3 className="mt-0.5 text-sm font-semibold leading-snug text-slate-900">
              {displayTitle}
            </h3>
            <p className="mt-0.5 truncate text-xs text-slate-500">
              {paper.authors && paper.authors.length > 0
                ? paper.authors.join(", ")
                : paper.original_filename}
              {paper.publication_year ? ` (${paper.publication_year})` : ""}
            </p>
          </div>
          {answer.abstained ? (
            <Badge tone="warning">Insufficient evidence</Badge>
          ) : (
            <Badge tone="success">
              {answer.citations.length} {answer.citations.length === 1 ? "source" : "sources"}
            </Badge>
          )}
        </div>

        {answer.abstained ? (
          <div className="space-y-1.5 rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900">
            <div className="flex items-start gap-2.5">
              <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
              <div className="space-y-1">
                <p className="font-semibold">Insufficient evidence</p>
                <p className="leading-relaxed text-amber-800">
                  {answer.abstention_reason ||
                    "This paper does not provide enough verifiable information for this section."}
                </p>
              </div>
            </div>
          </div>
        ) : (
          <div className="space-y-4">
            {answer.answer_sections.explanation ? (
              <div className="space-y-1">
                <h4 className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                  Summary
                </h4>
                <p className="whitespace-pre-wrap text-xs leading-relaxed text-slate-700 sm:text-sm">
                  {answer.answer_sections.explanation}
                </p>
              </div>
            ) : null}

            {answer.answer_sections.direct_evidence.length > 0 ? (
              <div className="space-y-2">
                <h4 className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                  Supporting Evidence
                </h4>
                <ul className="space-y-2">
                  {answer.answer_sections.direct_evidence.map((item, idx) => (
                    <li
                      key={`${paper.id}-ev-${idx}`}
                      className="rounded-lg border border-slate-200 bg-white px-3 py-2.5 text-xs leading-relaxed text-slate-700"
                    >
                      <span>{item.statement}</span>
                      {item.citation_ids.length > 0 ? (
                        <span className="ml-2 inline-flex flex-wrap items-center gap-1 align-middle">
                          {item.citation_ids.map((cid) => {
                            const cit = citationMap.get(cid);
                            const verified = isCitationVerified(cit);
                            const active =
                              selectedCitationId === cid && cit?.document_id === paper.id;
                            return (
                              <button
                                key={`${paper.id}-ev-${idx}-${cid}`}
                                type="button"
                                disabled={!cit}
                                onClick={() => cit && onSelectCitation(cit)}
                                title={
                                  cit
                                    ? `${cit.document_title || cit.original_filename || "Source"} (p. ${cit.page_number})`
                                    : "Source unavailable"
                                }
                                className={`inline-flex items-center gap-1 rounded border px-1.5 py-0.5 font-mono text-[10px] font-semibold transition-colors ${
                                  active
                                    ? "border-indigo-600 bg-indigo-600 text-white"
                                    : cit
                                      ? "border-indigo-200 bg-indigo-50 text-indigo-700 hover:border-indigo-300 hover:bg-indigo-100"
                                      : "border-slate-200 bg-slate-100 text-slate-400"
                                }`}
                              >
                                {verified ? (
                                  <CheckCircle2 className="h-2.5 w-2.5 text-emerald-600" />
                                ) : null}
                                [{cid}]
                              </button>
                            );
                          })}
                        </span>
                      ) : null}
                    </li>
                  ))}
                </ul>
              </div>
            ) : null}

            {answer.answer_sections.conflicts_or_gaps ? (
              <div className="flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50/70 px-3 py-2 text-xs text-amber-900">
                <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-600" />
                <span>{answer.answer_sections.conflicts_or_gaps}</span>
              </div>
            ) : null}

            {answer.citations.length > 0 ? (
              <div className="space-y-2 border-t border-slate-200 pt-3">
                <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                  Citations ({answer.citations.length})
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {answer.citations.map((cit) => {
                    const verified = isCitationVerified(cit);
                    const active =
                      selectedCitationId === cit.citation_id &&
                      cit.document_id === paper.id;
                    return (
                      <button
                        key={`${paper.id}-cit-${cit.citation_id}`}
                        type="button"
                        onClick={() => onSelectCitation(cit)}
                        className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-[11px] transition-colors ${
                          active
                            ? "border-indigo-500 bg-indigo-50 text-indigo-900"
                            : "border-slate-200 bg-white text-slate-700 hover:border-indigo-300"
                        }`}
                      >
                        <FileSearch className="h-3 w-3 text-indigo-600" />
                        <span className="font-mono font-semibold text-indigo-700">
                          [{cit.citation_id}]
                        </span>
                        <span className="text-slate-500">p.{cit.page_number}</span>
                        {verified ? (
                          <CheckCircle2 className="h-3 w-3 text-emerald-600" />
                        ) : null}
                      </button>
                    );
                  })}
                </div>
              </div>
            ) : null}
          </div>
        )}
      </div>
    </div>
  );
}

function CompareWorkspace() {
  const searchParams = useSearchParams();
  const initialP1Ref = useRef(searchParams.get("p1"));
  const initialP2Ref = useRef(searchParams.get("p2"));

  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [docsLoading, setDocsLoading] = useState(true);
  const [docsError, setDocsError] = useState<string | null>(null);

  const [slot1Id, setSlot1Id] = useState<string | null>(() => initialP1Ref.current);
  const [slot2Id, setSlot2Id] = useState<string | null>(() =>
    initialP2Ref.current && initialP2Ref.current !== initialP1Ref.current
      ? initialP2Ref.current
      : null
  );
  const [activePickerSlot, setActivePickerSlot] = useState<1 | 2 | null>(null);
  const [pickerSearch, setPickerSearch] = useState("");

  const [selectedDimension, setSelectedDimension] =
    useState<ComparisonDimension>("methodology");

  const [resultsCache, setResultsCache] = useState<Record<string, CompareResponse>>({});
  const [comparing, setComparing] = useState(false);
  const [compareError, setCompareError] = useState<string | null>(null);
  const [selectedCitation, setSelectedCitation] = useState<CitationSourceMetadata | null>(
    null
  );

  const loadDocuments = useCallback(async (signal?: AbortSignal) => {
    setDocsLoading(true);
    setDocsError(null);
    try {
      const res = await listDocuments({ limit: 100, offset: 0, signal });
      setDocuments(res.items);
    } catch (err) {
      if ((err as Error).name !== "AbortError") {
        setDocsError(
          err instanceof Error
            ? err.message
            : "Unable to load papers from your library."
        );
      }
    } finally {
      setDocsLoading(false);
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void loadDocuments(controller.signal);
    return () => controller.abort();
  }, [loadDocuments]);

  const slot1Doc = useMemo(
    () => documents.find((d) => d.id === slot1Id) ?? null,
    [documents, slot1Id]
  );
  const slot2Doc = useMemo(
    () => documents.find((d) => d.id === slot2Id) ?? null,
    [documents, slot2Id]
  );

  const filteredPickerDocs = useMemo(() => {
    const q = pickerSearch.trim().toLowerCase();
    if (!q) return documents;
    return documents.filter((doc) => {
      const title = (doc.title || "").toLowerCase();
      const filename = doc.original_filename.toLowerCase();
      const authors = (doc.authors || []).join(" ").toLowerCase();
      return title.includes(q) || filename.includes(q) || authors.includes(q);
    });
  }, [documents, pickerSearch]);

  const openPickerForSlot = (slot: 1 | 2) => {
    setPickerSearch("");
    setActivePickerSlot(slot);
  };

  const handleAssignPaper = (docId: string) => {
    if (activePickerSlot === 1) {
      if (docId === slot2Id) return;
      setSlot1Id(docId);
    } else if (activePickerSlot === 2) {
      if (docId === slot1Id) return;
      setSlot2Id(docId);
    }
    setActivePickerSlot(null);
    setCompareError(null);
    setSelectedCitation(null);
  };

  const handleRemoveSlot = (slot: 1 | 2) => {
    if (slot === 1) setSlot1Id(null);
    if (slot === 2) setSlot2Id(null);
    setCompareError(null);
    setSelectedCitation(null);
  };

  const handleSwapSlots = () => {
    if (!slot1Id && !slot2Id) return;
    setSlot1Id(slot2Id);
    setSlot2Id(slot1Id);
    setSelectedCitation(null);
  };

  const runDimensionComparison = useCallback(
    async (dimensionToRun: ComparisonDimension) => {
      if (!slot1Id || !slot2Id || slot1Id === slot2Id) return;
      const cacheKey = buildComparisonCacheKey(slot1Id, slot2Id, dimensionToRun);
      if (resultsCache[cacheKey]) {
        return;
      }
      setComparing(true);
      setCompareError(null);
      setSelectedCitation(null);
      try {
        const res = await comparePapers({
          paper_1_id: slot1Id,
          paper_2_id: slot2Id,
          dimension: dimensionToRun,
          retrieval_strategy: "hybrid",
          top_k: 10,
        });
        setResultsCache((prev) => ({
          ...prev,
          [cacheKey]: res,
        }));
      } catch (err) {
        setCompareError(
          err instanceof Error ? err.message : "Unable to compare selected papers."
        );
      } finally {
        setComparing(false);
      }
    },
    [resultsCache, slot1Id, slot2Id]
  );

  const handleSelectDimension = (dimension: ComparisonDimension) => {
    setSelectedDimension(dimension);
    setSelectedCitation(null);
    if (slot1Id && slot2Id && slot1Id !== slot2Id) {
      void runDimensionComparison(dimension);
    }
  };

  const activeCacheKey =
    slot1Id && slot2Id
      ? buildComparisonCacheKey(slot1Id, slot2Id, selectedDimension)
      : null;
  const activeComparison = activeCacheKey ? resultsCache[activeCacheKey] ?? null : null;
  const activeDimensionMeta =
    COMPARISON_DIMENSIONS.find((d) => d.id === selectedDimension) ??
    COMPARISON_DIMENSIONS[0];
  const canCompare = Boolean(slot1Doc && slot2Doc && slot1Doc.id !== slot2Doc.id);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Compare Papers"
        description="Select any two papers to compare their methodology, datasets, findings, and limitations side by side."
      />

      {docsError ? (
        <div className="flex items-start justify-between gap-3 rounded-xl border border-rose-200 bg-rose-50 p-4 text-xs text-rose-800">
          <div className="flex items-start gap-2.5">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
            <div>
              <p className="font-semibold">Unable to load papers</p>
              <p className="mt-0.5 text-rose-700">{docsError}</p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => void loadDocuments()}
            className="rounded-lg border border-rose-300 bg-white px-3 py-1 font-medium text-rose-700 hover:bg-rose-50"
          >
            Retry
          </button>
        </div>
      ) : null}

      {/* Steps 1-3: Select Papers & Compare */}
      <section className="space-y-4">
        <div className="grid gap-4 md:grid-cols-2">
          {[
            { slot: 1 as const, step: "Step 1", label: "First Paper", doc: slot1Doc },
            { slot: 2 as const, step: "Step 2", label: "Second Paper", doc: slot2Doc },
          ].map(({ slot, step, label, doc }) => (
            <Card key={slot} className="p-5">
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-[11px] font-semibold text-indigo-700">
                    {step}
                  </span>
                  <span className="text-xs font-semibold text-slate-700">{label}</span>
                </div>
                {doc ? (
                  <StatusBadge
                    status={doc.processing_status}
                    embeddingStatus={doc.embedding_status}
                  />
                ) : (
                  <Badge tone="neutral">Not selected</Badge>
                )}
              </div>

              {doc ? (
                <div className="mt-3 space-y-3 rounded-lg border border-indigo-200 bg-indigo-50/40 p-4">
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <h2 className="line-clamp-2 text-sm font-semibold text-slate-900">
                        {doc.title || doc.original_filename}
                      </h2>
                      <p className="mt-1 truncate text-xs text-slate-500">
                        {doc.authors && doc.authors.length > 0
                          ? doc.authors.join(", ")
                          : doc.original_filename}
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => handleRemoveSlot(slot)}
                      aria-label={`Remove paper from Slot ${slot}`}
                      title="Remove paper"
                      className="rounded-md border border-slate-200 bg-white p-1 text-slate-400 hover:border-rose-200 hover:text-rose-600"
                    >
                      <X className="h-3.5 w-3.5" />
                    </button>
                  </div>

                  <div className="flex flex-wrap items-center justify-between gap-2 border-t border-indigo-100 pt-2.5 text-[11px] text-slate-500">
                    <div className="flex flex-wrap items-center gap-3">
                      <span className="inline-flex items-center gap-1">
                        <FileText className="h-3 w-3 text-indigo-600" />
                        {doc.total_pages} pages
                      </span>
                      {doc.publication_year ? (
                        <span className="inline-flex items-center gap-1">
                          <Calendar className="h-3 w-3 text-slate-400" />
                          {doc.publication_year}
                        </span>
                      ) : null}
                    </div>
                    <button
                      type="button"
                      onClick={() => openPickerForSlot(slot)}
                      className="font-semibold text-indigo-600 hover:text-indigo-700"
                    >
                      Change paper
                    </button>
                  </div>
                </div>
              ) : (
                <div className="mt-3 flex items-center justify-between gap-3 rounded-lg border border-dashed border-slate-200 bg-slate-50 px-4 py-3.5">
                  <span className="text-xs text-slate-500">
                    {docsLoading
                      ? "Loading your library..."
                      : `Choose from ${documents.length} paper(s)`}
                  </span>
                  <button
                    type="button"
                    onClick={() => openPickerForSlot(slot)}
                    disabled={docsLoading}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-indigo-200 bg-white px-3 py-1.5 text-xs font-semibold text-indigo-700 shadow-sm transition-colors hover:bg-indigo-50 disabled:opacity-50"
                  >
                    <PlusCircle className="h-3.5 w-3.5" />
                    Select
                  </button>
                </div>
              )}
            </Card>
          ))}
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white px-4 py-3 shadow-sm">
          <div className="flex items-center gap-2 text-xs text-slate-600">
            <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-[11px] font-semibold text-indigo-700">
              Step 3
            </span>
            <span>
              {canCompare
                ? "Click Compare Papers to analyze both studies side by side."
                : "Select two different papers above to compare."}
            </span>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {(slot1Id || slot2Id) ? (
              <button
                type="button"
                onClick={handleSwapSlots}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
              >
                <ArrowLeftRight className="h-3.5 w-3.5 text-slate-500" />
                Swap
              </button>
            ) : null}

            <button
              type="button"
              disabled={!canCompare || comparing}
              onClick={() => void runDimensionComparison(selectedDimension)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white transition-colors hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-40"
            >
              {comparing ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <GitCompareArrows className="h-3.5 w-3.5" />
              )}
              Compare Papers
            </button>
          </div>
        </div>
      </section>

      {compareError ? (
        <div className="flex items-start justify-between gap-3 rounded-xl border border-rose-200 bg-rose-50 p-4 text-xs text-rose-800">
          <div className="flex items-start gap-2.5">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
            <span>{compareError}</span>
          </div>
          <button
            type="button"
            disabled={!canCompare || comparing}
            onClick={() => void runDimensionComparison(selectedDimension)}
            className="rounded-lg border border-rose-300 bg-white px-3 py-1 font-medium text-rose-700 hover:bg-rose-50 disabled:opacity-40"
          >
            Retry
          </button>
        </div>
      ) : null}

      {/* Step 4: View Comparison */}
      <Card>
        <CardHeader
          title="Comparison Results"
          description="Switch tabs to compare Methodology, Datasets & Benchmarks, Key Findings, and Limitations."
          action={
            <div className="flex flex-wrap gap-1.5">
              {COMPARISON_DIMENSIONS.map((dimension) => {
                const cached =
                  slot1Id && slot2Id
                    ? Boolean(
                        resultsCache[
                          buildComparisonCacheKey(slot1Id, slot2Id, dimension.id)
                        ]
                      )
                    : false;
                return (
                  <button
                    key={dimension.id}
                    type="button"
                    onClick={() => handleSelectDimension(dimension.id)}
                    className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition-colors ${
                      selectedDimension === dimension.id
                        ? "bg-indigo-600 text-white"
                        : "bg-slate-100 text-slate-600 hover:bg-slate-200 hover:text-slate-900"
                    }`}
                  >
                    {dimension.label}
                    {cached ? (
                      <CheckCircle2
                        className={`h-3 w-3 ${
                          selectedDimension === dimension.id
                            ? "text-indigo-100"
                            : "text-emerald-600"
                        }`}
                      />
                    ) : null}
                  </button>
                );
              })}
            </div>
          }
        />
        <CardContent>
          {!canCompare ? (
            <EmptyState
              icon={GitCompareArrows}
              badgeText={activeDimensionMeta.label}
              title={
                slot1Doc || slot2Doc
                  ? "Select one more paper to compare"
                  : "Select two papers above to get started"
              }
              description="Each paper is analyzed independently using its own pages and verified citations."
            />
          ) : comparing ? (
            <div className="grid gap-4 lg:grid-cols-2">
              {[1, 2].map((col) => (
                <div
                  key={col}
                  className="flex h-56 flex-col items-center justify-center gap-3 rounded-xl border border-slate-200 bg-slate-50 p-6 text-xs text-slate-600"
                >
                  <Loader2 className="h-5 w-5 animate-spin text-indigo-600" />
                  <p className="font-medium">
                    Analyzing {activeDimensionMeta.label} for Paper {col}...
                  </p>
                </div>
              ))}
            </div>
          ) : activeComparison && slot1Doc && slot2Doc ? (
            <div className="grid gap-4 lg:grid-cols-2">
              <CompareResultColumn
                slotNumber={1}
                paper={slot1Doc}
                result={activeComparison.paper_1}
                selectedCitationId={selectedCitation?.citation_id ?? null}
                onSelectCitation={setSelectedCitation}
              />
              <CompareResultColumn
                slotNumber={2}
                paper={slot2Doc}
                result={activeComparison.paper_2}
                selectedCitationId={selectedCitation?.citation_id ?? null}
                onSelectCitation={setSelectedCitation}
              />
            </div>
          ) : (
            <EmptyState
              icon={GitCompareArrows}
              badgeText={activeDimensionMeta.label}
              title={`Ready to compare ${activeDimensionMeta.label}`}
              description="Click 'Compare Papers' above to generate a side-by-side cited comparison."
              action={
                <button
                  type="button"
                  onClick={() => void runDimensionComparison(selectedDimension)}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700"
                >
                  <GitCompareArrows className="h-3.5 w-3.5" />
                  Compare Papers
                </button>
              }
            />
          )}
        </CardContent>
      </Card>

      {activePickerSlot !== null ? (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="select-paper-dialog-title"
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-sm"
        >
          <div className="flex max-h-[82vh] w-full max-w-2xl flex-col rounded-xl border border-slate-200 bg-white shadow-2xl">
            <div className="flex items-start justify-between gap-3 border-b border-slate-200 px-5 py-4">
              <div>
                <h2
                  id="select-paper-dialog-title"
                  className="text-sm font-semibold text-slate-900"
                >
                  Select Paper for Slot {activePickerSlot}
                </h2>
                <p className="mt-0.5 text-xs text-slate-500">
                  Choose a research paper from your library.
                </p>
              </div>
              <button
                type="button"
                aria-label="Close document picker"
                onClick={() => setActivePickerSlot(null)}
                className="rounded-lg border border-slate-200 bg-white p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-900"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="border-b border-slate-100 px-5 py-3">
              <div className="relative">
                <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
                <input
                  type="text"
                  value={pickerSearch}
                  onChange={(e) => setPickerSearch(e.target.value)}
                  placeholder="Search papers by title, author, or filename..."
                  aria-label="Filter papers"
                  autoFocus
                  className="w-full rounded-lg border border-slate-200 bg-slate-50 py-2 pl-9 pr-3 text-xs text-slate-900 placeholder:text-slate-400 focus:border-indigo-500 focus:bg-white focus:outline-none"
                />
              </div>
            </div>

            <div className="flex-1 space-y-2 overflow-y-auto p-4">
              {docsLoading ? (
                <div className="flex items-center justify-center py-10 text-xs text-slate-500">
                  <Loader2 className="mr-2 h-4 w-4 animate-spin text-indigo-600" />
                  Loading your library...
                </div>
              ) : filteredPickerDocs.length === 0 ? (
                <p className="py-8 text-center text-xs text-slate-500">
                  No papers match your search.
                </p>
              ) : (
                filteredPickerDocs.map((doc) => {
                  const assignedOtherSlot =
                    (activePickerSlot === 1 && doc.id === slot2Id) ||
                    (activePickerSlot === 2 && doc.id === slot1Id);
                  const assignedCurrentSlot =
                    (activePickerSlot === 1 && doc.id === slot1Id) ||
                    (activePickerSlot === 2 && doc.id === slot2Id);

                  return (
                    <button
                      key={doc.id}
                      type="button"
                      disabled={assignedOtherSlot}
                      onClick={() => handleAssignPaper(doc.id)}
                      className={`w-full rounded-xl border p-3.5 text-left transition-colors ${
                        assignedCurrentSlot
                          ? "border-indigo-400 bg-indigo-50/60"
                          : assignedOtherSlot
                            ? "cursor-not-allowed border-slate-200 bg-slate-50 opacity-55"
                            : "border-slate-200 bg-white hover:border-indigo-300 hover:bg-indigo-50/30"
                      }`}
                    >
                      <div className="flex flex-wrap items-start justify-between gap-2">
                        <div className="min-w-0 flex-1">
                          <p className="text-xs font-semibold text-slate-900">
                            {doc.title || doc.original_filename}
                          </p>
                          <p className="mt-1 truncate text-[11px] text-slate-500">
                            {doc.authors && doc.authors.length > 0
                              ? doc.authors.join(", ")
                              : doc.original_filename}
                            {doc.publication_year ? ` • ${doc.publication_year}` : ""}
                          </p>
                        </div>
                        <div className="flex shrink-0 flex-wrap items-center gap-1.5">
                          {assignedOtherSlot ? (
                            <Badge tone="warning">
                              In Slot {activePickerSlot === 1 ? 2 : 1}
                            </Badge>
                          ) : null}
                          {assignedCurrentSlot ? <Badge tone="info">Selected</Badge> : null}
                          <StatusBadge
                            status={doc.processing_status}
                            embeddingStatus={doc.embedding_status}
                          />
                        </div>
                      </div>
                      <div className="mt-2 text-[11px] text-slate-400">
                        {doc.total_pages} pages
                      </div>
                    </button>
                  );
                })
              )}
            </div>
          </div>
        </div>
      ) : null}

      <CitationDrawer
        citation={selectedCitation}
        onClose={() => setSelectedCitation(null)}
      />
    </div>
  );
}

export default function PaperComparisonPage() {
  return (
    <Suspense
      fallback={
        <div className="flex items-center justify-center py-20 text-sm text-slate-500">
          <Loader2 className="mr-2 h-4 w-4 animate-spin text-indigo-600" />
          Loading Paper Comparison...
        </div>
      }
    >
      <CompareWorkspace />
    </Suspense>
  );
}
