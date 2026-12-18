"use client";

import { BookOpen, CheckCircle2, FileText, X } from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { isCitationVerified } from "@/lib/chatUtils";
import type { CitationSourceMetadata } from "@/types/chat";

interface CitationDrawerProps {
  citation: CitationSourceMetadata | null;
  onClose: () => void;
}

export function CitationDrawer({ citation, onClose }: CitationDrawerProps) {
  if (!citation) return null;

  const verified = isCitationVerified(citation);
  const title = citation.document_title || citation.original_filename || "Research Paper";

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="citation-drawer-title"
      className="fixed inset-0 z-50 flex justify-end bg-slate-900/40 backdrop-blur-sm"
    >
      <div className="flex h-full w-full max-w-lg flex-col border-l border-slate-200 bg-white shadow-2xl">
        <div className="flex items-start justify-between gap-3 border-b border-slate-200 px-5 py-4">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded border border-indigo-200 bg-indigo-50 px-2 py-0.5 font-mono text-xs font-semibold text-indigo-700">
                [{citation.citation_id}]
              </span>
              {verified ? (
                <Badge tone="success">
                  <CheckCircle2 className="h-3 w-3" />
                  Verified Source
                </Badge>
              ) : (
                <Badge tone="warning">Unverified Source</Badge>
              )}
            </div>
            <h2
              id="citation-drawer-title"
              className="mt-2 text-sm font-semibold leading-snug text-slate-900"
            >
              {title}
            </h2>
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label="Close citation inspector"
            className="rounded-lg border border-slate-200 bg-white p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-900"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="flex-1 space-y-5 overflow-y-auto p-5">
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-3.5 text-xs">
            <span className="flex items-center gap-1.5 text-[11px] font-medium text-slate-500">
              <BookOpen className="h-3.5 w-3.5 text-indigo-600" />
              Location in Paper
            </span>
            <p className="mt-1 font-semibold text-slate-900">
              Page {citation.page_number}
              {citation.section_name ? ` • ${citation.section_name}` : ""}
            </p>
          </div>

          {(citation.authors && citation.authors.length > 0) || citation.publication_year ? (
            <div className="space-y-1.5 rounded-lg border border-slate-200 bg-slate-50/70 p-3.5 text-xs text-slate-600">
              {citation.authors && citation.authors.length > 0 ? (
                <p>
                  <span className="font-medium text-slate-500">Authors: </span>
                  <span className="text-slate-900">{citation.authors.join(", ")}</span>
                </p>
              ) : null}
              {citation.publication_year ? (
                <p>
                  <span className="font-medium text-slate-500">Publication Year: </span>
                  <span className="text-slate-900">{citation.publication_year}</span>
                </p>
              ) : null}
            </div>
          ) : null}

          <div className="space-y-2">
            <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-900">
              <FileText className="h-3.5 w-3.5 text-indigo-600" />
              Verbatim Source Excerpt
            </div>
            <blockquote className="rounded-xl border border-indigo-100 bg-indigo-50/40 p-4 text-xs leading-relaxed text-slate-800">
              &ldquo;{citation.excerpt}&rdquo;
            </blockquote>
            <p className="text-[11px] text-slate-500">
              Quoted directly from Page {citation.page_number} of the uploaded PDF.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
