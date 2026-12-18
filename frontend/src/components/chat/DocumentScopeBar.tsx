"use client";

import { BookOpen, Check, ChevronDown, FileText, FolderOpen, Save, ShieldOff } from "lucide-react";
import { useState } from "react";
import { Badge } from "@/components/ui/Badge";
import type { DocumentScopeMode } from "@/types/chat";
import type { DocumentItem } from "@/types/document";

interface DocumentScopeBarProps {
  documents: DocumentItem[];
  documentsLoading: boolean;
  scopeMode: DocumentScopeMode;
  selectedDocIds: string[];
  hasActiveConversation: boolean;
  scopeDirty: boolean;
  savingScope: boolean;
  onChangeScopeMode: (mode: DocumentScopeMode) => void;
  onToggleDocument: (documentId: string) => void;
  onSaveConversationScope: () => Promise<void>;
}

export function DocumentScopeBar({
  documents,
  documentsLoading,
  scopeMode,
  selectedDocIds,
  hasActiveConversation,
  scopeDirty,
  savingScope,
  onChangeScopeMode,
  onToggleDocument,
  onSaveConversationScope,
}: DocumentScopeBarProps) {
  const [pickerOpen, setPickerOpen] = useState(false);

  const selectedCount = selectedDocIds.length;
  const readyCount = documents.filter((d) => d.processing_status === "COMPLETED").length;

  return (
    <div className="space-y-2.5 border-b border-slate-200 bg-slate-50/70 px-4 py-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-1.5">
          <span className="mr-1 text-xs font-medium text-slate-500">Search in:</span>

          <button
            type="button"
            onClick={() => {
              onChangeScopeMode("library");
              setPickerOpen(false);
            }}
            className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors ${
              scopeMode === "library"
                ? "border-indigo-300 bg-indigo-50 text-indigo-700"
                : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
            }`}
          >
            <BookOpen className="h-3.5 w-3.5" />
            Entire Library ({readyCount})
          </button>

          <button
            type="button"
            onClick={() => {
              onChangeScopeMode("selected");
              setPickerOpen(true);
            }}
            className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors ${
              scopeMode === "selected"
                ? "border-indigo-300 bg-indigo-50 text-indigo-700"
                : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
            }`}
          >
            <FileText className="h-3.5 w-3.5" />
            Selected Papers ({selectedCount})
            <ChevronDown className="h-3.5 w-3.5" />
          </button>

          <button
            type="button"
            onClick={() => {
              onChangeScopeMode("empty");
              setPickerOpen(false);
            }}
            className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors ${
              scopeMode === "empty"
                ? "border-amber-300 bg-amber-50 text-amber-800"
                : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
            }`}
          >
            <ShieldOff className="h-3.5 w-3.5" />
            No Papers Selected
          </button>
        </div>

        {hasActiveConversation && scopeDirty && scopeMode !== "empty" ? (
          <button
            type="button"
            disabled={savingScope}
            onClick={() => void onSaveConversationScope()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-200 bg-emerald-50 px-2.5 py-1 text-xs font-medium text-emerald-700 hover:bg-emerald-100 disabled:opacity-40"
          >
            <Save className="h-3 w-3" />
            {savingScope ? "Saving..." : "Save paper selection"}
          </button>
        ) : null}
      </div>

      {scopeMode === "empty" ? (
        <div className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800">
          No papers are selected. Answers will not be generated until you choose papers or switch
          to Entire Library.
        </div>
      ) : null}

      {scopeMode === "selected" ? (
        <div className="space-y-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-1.5">
              {selectedCount === 0 ? (
                <Badge tone="warning">Select at least one paper below to ask a question</Badge>
              ) : (
                selectedDocIds.map((docId) => {
                  const doc = documents.find((d) => d.id === docId);
                  return (
                    <Badge key={docId} tone="info" className="max-w-[240px] truncate">
                      {doc ? doc.title || doc.original_filename : "Selected paper"}
                    </Badge>
                  );
                })
              )}
            </div>
            <button
              type="button"
              onClick={() => setPickerOpen((prev) => !prev)}
              className="text-xs font-medium text-indigo-600 hover:text-indigo-700"
            >
              {pickerOpen ? "Done choosing" : "Choose papers"}
            </button>
          </div>

          {pickerOpen ? (
            <div className="max-h-48 space-y-1 overflow-y-auto rounded-lg border border-slate-200 bg-white p-2 shadow-sm">
              {documentsLoading ? (
                <p className="p-2 text-xs text-slate-500">Loading your library...</p>
              ) : documents.length === 0 ? (
                <div className="flex items-center gap-2 p-2 text-xs text-slate-500">
                  <FolderOpen className="h-4 w-4 text-slate-400" />
                  <span>No papers uploaded yet. Upload PDFs in My Library first.</span>
                </div>
              ) : (
                documents.map((doc) => {
                  const checked = selectedDocIds.includes(doc.id);
                  const ready =
                    doc.processing_status === "COMPLETED" &&
                    doc.embedding_status === "COMPLETED";

                  return (
                    <button
                      key={doc.id}
                      type="button"
                      onClick={() => onToggleDocument(doc.id)}
                      className={`flex w-full items-center justify-between gap-2 rounded-md border px-2.5 py-2 text-left text-xs transition-colors ${
                        checked
                          ? "border-indigo-200 bg-indigo-50/70 text-slate-900"
                          : "border-transparent text-slate-700 hover:bg-slate-50"
                      }`}
                    >
                      <div className="flex min-w-0 items-center gap-2">
                        <span
                          className={`flex h-4 w-4 shrink-0 items-center justify-center rounded border ${
                            checked
                              ? "border-indigo-600 bg-indigo-600 text-white"
                              : "border-slate-300 bg-white text-transparent"
                          }`}
                        >
                          <Check className="h-3 w-3 stroke-[3]" />
                        </span>
                        <span className="truncate font-medium">
                          {doc.title || doc.original_filename}
                        </span>
                      </div>
                      <span
                        className={`shrink-0 text-[11px] font-medium ${
                          ready ? "text-emerald-600" : "text-amber-600"
                        }`}
                      >
                        {ready ? "Ready" : "Processing"}
                      </span>
                    </button>
                  );
                })
              )}
            </div>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}
