"use client";

import {
  AlertTriangle,
  BookOpenCheck,
  CheckCircle2,
  FileSearch,
  ShieldAlert,
  User,
} from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import {
  indexCitationsById,
  isCitationVerified,
  normalizeAssistantMessage,
} from "@/lib/chatUtils";
import type {
  ChatTurnResponse,
  CitationSourceMetadata,
  MessageResponse,
} from "@/types/chat";

interface GroundedMessageCardProps {
  message: MessageResponse;
  liveTurn?: ChatTurnResponse | null;
  selectedCitationId?: string | null;
  onSelectCitation: (citation: CitationSourceMetadata) => void;
}

export function GroundedMessageCard({
  message,
  liveTurn,
  selectedCitationId,
  onSelectCitation,
}: GroundedMessageCardProps) {
  if (message.role === "user") {
    return (
      <div className="flex justify-end">
        <div className="max-w-2xl rounded-2xl rounded-br-sm bg-indigo-600 px-4 py-3 text-sm text-white shadow-sm">
          <div className="mb-1 flex items-center gap-1.5 text-[11px] font-medium text-indigo-100">
            <User className="h-3 w-3" />
            You
          </div>
          <p className="whitespace-pre-wrap leading-relaxed">{message.content}</p>
        </div>
      </div>
    );
  }

  const view = normalizeAssistantMessage(message, liveTurn);
  const citationMap = indexCitationsById(view.citations);

  return (
    <div className="flex justify-start">
      <div className="w-full max-w-4xl space-y-4 rounded-2xl rounded-bl-sm border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
          <div className="flex items-center gap-2">
            <span className="flex h-6 w-6 items-center justify-center rounded-md bg-indigo-50 text-indigo-600">
              {view.abstained ? (
                <ShieldAlert className="h-3.5 w-3.5 text-amber-600" />
              ) : (
                <BookOpenCheck className="h-3.5 w-3.5" />
              )}
            </span>
            <span className="text-xs font-semibold text-slate-900">ResearchLens AI</span>
            {view.abstained ? (
              <Badge tone="warning">Insufficient Evidence</Badge>
            ) : view.grounded ? (
              <Badge tone="success">Cited from Papers</Badge>
            ) : null}
          </div>
        </div>

        {view.abstained ? (
          <div className="space-y-1.5 rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900">
            <div className="flex items-start gap-2.5">
              <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
              <div className="space-y-1">
                <p className="font-semibold">Not enough evidence in the selected papers</p>
                <p className="leading-relaxed text-amber-800">
                  {view.abstentionReason ||
                    "The selected papers do not contain enough verifiable evidence to answer this question."}
                </p>
              </div>
            </div>
          </div>
        ) : (
          <div className="space-y-4">
            {view.explanation ? (
              <div className="space-y-1.5">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Answer
                </h3>
                <p className="whitespace-pre-wrap text-sm leading-relaxed text-slate-800">
                  {view.explanation}
                </p>
              </div>
            ) : null}

            {view.directEvidence.length > 0 ? (
              <div className="space-y-2">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Key Findings &amp; Supporting Evidence
                </h3>
                <ul className="space-y-2">
                  {view.directEvidence.map((item, idx) => (
                    <li
                      key={`${message.id}-ev-${idx}`}
                      className="rounded-lg border border-slate-200 bg-slate-50/70 px-3.5 py-2.5 text-xs leading-relaxed text-slate-700"
                    >
                      <span>{item.statement}</span>
                      {item.citation_ids.length > 0 ? (
                        <span className="ml-2 inline-flex flex-wrap items-center gap-1 align-middle">
                          {item.citation_ids.map((cid) => {
                            const citation = citationMap.get(cid);
                            const verified = isCitationVerified(citation);
                            const active = selectedCitationId === cid;
                            return (
                              <button
                                key={`${message.id}-ev-${idx}-${cid}`}
                                type="button"
                                disabled={!citation}
                                onClick={() => citation && onSelectCitation(citation)}
                                title={
                                  citation
                                    ? `${citation.document_title || citation.original_filename || "Source"} (p. ${citation.page_number})`
                                    : "Source unavailable"
                                }
                                className={`inline-flex items-center gap-1 rounded border px-1.5 py-0.5 font-mono text-[10px] font-semibold transition-colors ${
                                  active
                                    ? "border-indigo-600 bg-indigo-600 text-white"
                                    : citation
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

            {view.conflictsOrGaps ? (
              <div className="flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50/70 px-3.5 py-2.5 text-xs text-amber-900">
                <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-600" />
                <div>
                  <span className="font-semibold">Evidence Gaps or Limitations: </span>
                  <span>{view.conflictsOrGaps}</span>
                </div>
              </div>
            ) : null}

            {view.citations.length > 0 ? (
              <div className="space-y-2 border-t border-slate-100 pt-3">
                <div className="flex items-center justify-between text-[11px] text-slate-500">
                  <span className="font-semibold uppercase tracking-wider">
                    Sources ({view.citations.length})
                  </span>
                  <span>Click any source to read its exact quote</span>
                </div>
                <div className="flex flex-wrap gap-2">
                  {view.citations.map((citation) => {
                    const verified = isCitationVerified(citation);
                    const isSelected = selectedCitationId === citation.citation_id;
                    const docLabel =
                      citation.document_title || citation.original_filename || "Research Paper";

                    return (
                      <button
                        key={`${message.id}-cit-${citation.citation_id}`}
                        type="button"
                        onClick={() => onSelectCitation(citation)}
                        className={`inline-flex max-w-xs items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-left text-xs transition-colors ${
                          isSelected
                            ? "border-indigo-500 bg-indigo-50 text-indigo-900"
                            : "border-slate-200 bg-slate-50 text-slate-700 hover:border-indigo-300 hover:bg-indigo-50/40"
                        }`}
                      >
                        <FileSearch className="h-3.5 w-3.5 shrink-0 text-indigo-600" />
                        <span className="font-mono font-semibold text-indigo-700">
                          [{citation.citation_id}]
                        </span>
                        <span className="truncate font-medium">{docLabel}</span>
                        <span className="shrink-0 text-[11px] text-slate-500">
                          p.{citation.page_number}
                        </span>
                        {verified ? (
                          <CheckCircle2
                            aria-label="Verified citation"
                            className="h-3 w-3 shrink-0 text-emerald-600"
                          />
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
