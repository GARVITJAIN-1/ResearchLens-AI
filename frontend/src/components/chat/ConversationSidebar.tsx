"use client";

import {
  Check,
  Loader2,
  MessageSquarePlus,
  Pencil,
  RefreshCw,
  Trash2,
  X,
} from "lucide-react";
import { useState, type KeyboardEvent } from "react";
import type { ConversationResponse } from "@/types/chat";

interface ConversationSidebarProps {
  conversations: ConversationResponse[];
  activeConversationId: string | null;
  loading: boolean;
  creating: boolean;
  busyConversationId: string | null;
  onSelect: (conversationId: string) => void;
  onCreateNew: () => void;
  onRefresh: () => void;
  onRename: (conversationId: string, nextTitle: string) => Promise<void>;
  onDelete: (conversationId: string) => Promise<void>;
}

function formatShortDate(iso: string): string {
  try {
    return new Date(iso).toLocaleDateString(undefined, {
      month: "short",
      day: "numeric",
    });
  } catch {
    return "";
  }
}

export function ConversationSidebar({
  conversations,
  activeConversationId,
  loading,
  creating,
  busyConversationId,
  onSelect,
  onCreateNew,
  onRefresh,
  onRename,
  onDelete,
}: ConversationSidebarProps) {
  const [editingId, setEditingId] = useState<string | null>(null);
  const [draftTitle, setDraftTitle] = useState("");
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null);

  const startEditing = (convo: ConversationResponse) => {
    setConfirmDeleteId(null);
    setEditingId(convo.id);
    setDraftTitle(convo.title);
  };

  const cancelEditing = () => {
    setEditingId(null);
    setDraftTitle("");
  };

  const commitRename = async (conversationId: string) => {
    const trimmed = draftTitle.trim();
    if (!trimmed) return;
    await onRename(conversationId, trimmed);
    setEditingId(null);
    setDraftTitle("");
  };

  const handleRenameKeyDown = (
    event: KeyboardEvent<HTMLInputElement>,
    conversationId: string
  ) => {
    if (event.key === "Enter") {
      event.preventDefault();
      void commitRename(conversationId);
    } else if (event.key === "Escape") {
      event.preventDefault();
      cancelEditing();
    }
  };

  return (
    <aside className="flex h-full flex-col rounded-xl border border-slate-200 bg-white shadow-sm">
      <div className="flex items-center justify-between gap-2 border-b border-slate-100 px-3.5 py-3">
        <div>
          <h2 className="text-xs font-semibold text-slate-900">Conversations</h2>
          <p className="text-[11px] text-slate-500">
            {conversations.length} saved {conversations.length === 1 ? "chat" : "chats"}
          </p>
        </div>
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={onRefresh}
            disabled={loading}
            aria-label="Refresh conversations"
            title="Refresh history"
            className="rounded-lg border border-slate-200 bg-white p-1.5 text-slate-500 hover:bg-slate-50 hover:text-slate-800 disabled:opacity-40"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
          </button>
          <button
            type="button"
            onClick={onCreateNew}
            disabled={creating}
            className="inline-flex items-center gap-1 rounded-lg bg-indigo-600 px-2.5 py-1.5 text-xs font-semibold text-white transition-colors hover:bg-indigo-700 disabled:opacity-50"
          >
            {creating ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <MessageSquarePlus className="h-3.5 w-3.5" />
            )}
            New
          </button>
        </div>
      </div>

      <div className="flex-1 space-y-1.5 overflow-y-auto p-2.5">
        {loading && conversations.length === 0 ? (
          <div className="space-y-2 p-1">
            {[1, 2, 3].map((slot) => (
              <div
                key={slot}
                className="h-14 animate-pulse rounded-lg border border-slate-100 bg-slate-100/80"
              />
            ))}
          </div>
        ) : conversations.length === 0 ? (
          <div className="rounded-lg border border-dashed border-slate-200 bg-slate-50 p-4 text-center text-xs text-slate-500">
            No conversations yet. Ask a question to begin.
          </div>
        ) : (
          conversations.map((convo) => {
            const isActive = convo.id === activeConversationId;
            const isBusy = busyConversationId === convo.id;
            const isEditing = editingId === convo.id;
            const isConfirmingDelete = confirmDeleteId === convo.id;

            return (
              <div
                key={convo.id}
                className={`group rounded-lg border p-2.5 transition-colors ${
                  isActive
                    ? "border-indigo-200 bg-indigo-50/70"
                    : "border-transparent bg-white hover:border-slate-200 hover:bg-slate-50"
                }`}
              >
                {isEditing ? (
                  <div className="flex items-center gap-1.5">
                    <input
                      type="text"
                      value={draftTitle}
                      onChange={(e) => setDraftTitle(e.target.value)}
                      onKeyDown={(e) => handleRenameKeyDown(e, convo.id)}
                      aria-label="Conversation title"
                      autoFocus
                      maxLength={255}
                      className="min-w-0 flex-1 rounded-md border border-indigo-400 bg-white px-2 py-1 text-xs text-slate-900 focus:outline-none"
                    />
                    <button
                      type="button"
                      disabled={isBusy || !draftTitle.trim()}
                      onClick={() => void commitRename(convo.id)}
                      aria-label="Save title"
                      className="rounded-md bg-indigo-600 p-1 text-white hover:bg-indigo-700 disabled:opacity-40"
                    >
                      <Check className="h-3 w-3" />
                    </button>
                    <button
                      type="button"
                      onClick={cancelEditing}
                      aria-label="Cancel rename"
                      className="rounded-md border border-slate-200 bg-white p-1 text-slate-500 hover:text-slate-800"
                    >
                      <X className="h-3 w-3" />
                    </button>
                  </div>
                ) : (
                  <div className="flex items-start justify-between gap-2">
                    <button
                      type="button"
                      onClick={() => onSelect(convo.id)}
                      className="min-w-0 flex-1 text-left"
                    >
                      <p
                        className={`truncate text-xs font-medium ${
                          isActive ? "text-indigo-900" : "text-slate-800"
                        }`}
                      >
                        {convo.title}
                      </p>
                      <div className="mt-1 flex flex-wrap items-center gap-1.5 text-[11px] text-slate-400">
                        <span>{formatShortDate(convo.updated_at)}</span>
                        <span>•</span>
                        <span>
                          {convo.document_scope_ids.length > 0
                            ? `${convo.document_scope_ids.length} paper${
                                convo.document_scope_ids.length === 1 ? "" : "s"
                              }`
                            : "Entire Library"}
                        </span>
                      </div>
                    </button>

                    <div className="flex shrink-0 items-center gap-0.5">
                      <button
                        type="button"
                        disabled={isBusy}
                        onClick={() => startEditing(convo)}
                        aria-label={`Rename ${convo.title}`}
                        title="Rename conversation"
                        className="rounded p-1 text-slate-400 hover:bg-slate-200/70 hover:text-slate-700 disabled:opacity-40"
                      >
                        <Pencil className="h-3 w-3" />
                      </button>
                      <button
                        type="button"
                        disabled={isBusy}
                        onClick={() =>
                          setConfirmDeleteId((prev) => (prev === convo.id ? null : convo.id))
                        }
                        aria-label={`Delete ${convo.title}`}
                        title="Delete conversation"
                        className="rounded p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600 disabled:opacity-40"
                      >
                        <Trash2 className="h-3 w-3" />
                      </button>
                    </div>
                  </div>
                )}

                {isConfirmingDelete ? (
                  <div className="mt-2 flex items-center justify-between gap-2 rounded-md border border-rose-200 bg-rose-50 px-2 py-1.5 text-[11px]">
                    <span className="text-rose-800">Delete chat?</span>
                    <div className="flex items-center gap-1">
                      <button
                        type="button"
                        disabled={isBusy}
                        onClick={() => {
                          void onDelete(convo.id).finally(() => setConfirmDeleteId(null));
                        }}
                        className="rounded bg-rose-600 px-2 py-0.5 font-semibold text-white hover:bg-rose-700 disabled:opacity-50"
                      >
                        {isBusy ? "..." : "Delete"}
                      </button>
                      <button
                        type="button"
                        disabled={isBusy}
                        onClick={() => setConfirmDeleteId(null)}
                        className="rounded border border-slate-200 bg-white px-1.5 py-0.5 text-slate-600 hover:text-slate-900"
                      >
                        Cancel
                      </button>
                    </div>
                  </div>
                ) : null}
              </div>
            );
          })
        )}
      </div>
    </aside>
  );
}
