"use client";

import {
  AlertCircle,
  Loader2,
  MessageSquare,
  RotateCcw,
  Send,
  Sparkles,
} from "lucide-react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import {
  Suspense,
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  type FormEvent,
  type KeyboardEvent,
} from "react";
import { CitationDrawer } from "@/components/chat/CitationDrawer";
import { ConversationSidebar } from "@/components/chat/ConversationSidebar";
import { DocumentScopeBar } from "@/components/chat/DocumentScopeBar";
import { GroundedMessageCard } from "@/components/chat/GroundedMessageCard";
import { EmptyState } from "@/components/ui/EmptyState";
import { PageHeader } from "@/components/ui/PageHeader";
import {
  ApiError,
  createConversation,
  deleteConversation,
  getConversation,
  listConversations,
  listDocuments,
  sendConversationMessage,
  updateConversation,
} from "@/lib/api";
import { deriveInitialScope, resolveTurnDocumentIds } from "@/lib/chatUtils";
import type {
  ChatTurnResponse,
  CitationSourceMetadata,
  ConversationResponse,
  DocumentScopeMode,
  MessageResponse,
  RetrievalStrategy,
} from "@/types/chat";
import type { DocumentItem } from "@/types/document";

const MAX_QUESTION_LENGTH = 4000;
const STRATEGY_STORAGE_KEY = "researchlens_preferred_retrieval_strategy";

const EXAMPLE_PROMPTS = [
  "What datasets and evaluation metrics are used in these studies?",
  "How do the proposed methodologies detect anomalies, and what limitations are noted?",
  "Summarize the main findings reported in the selected papers.",
];

function readAdvancedRetrievalStrategy(): RetrievalStrategy {
  if (typeof window === "undefined") return "hybrid";
  const saved = window.localStorage.getItem(STRATEGY_STORAGE_KEY);
  if (saved === "bm25" || saved === "dense" || saved === "hybrid") {
    return saved;
  }
  return "hybrid";
}

function ChatWorkspace() {
  const searchParams = useSearchParams();
  const docsParam = searchParams.get("docs");
  const initialQueryParam = searchParams.get("q");
  const initialConvoParam = searchParams.get("c");
  const initialDocsParamRef = useRef<string | null>(docsParam);
  const initialConvoParamRef = useRef<string | null>(initialConvoParam);

  const [conversations, setConversations] = useState<ConversationResponse[]>([]);
  const [conversationsLoading, setConversationsLoading] = useState(true);
  const [activeConversation, setActiveConversation] = useState<ConversationResponse | null>(null);
  const [threadLoading, setThreadLoading] = useState(false);

  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [documentsLoading, setDocumentsLoading] = useState(true);

  const initialScope = deriveInitialScope(undefined, docsParam);
  const [scopeMode, setScopeMode] = useState<DocumentScopeMode>(initialScope.mode);
  const [selectedDocIds, setSelectedDocIds] = useState<string[]>(initialScope.selectedIds);

  const [question, setQuestion] = useState(() => initialQueryParam?.trim() || "");
  const [pendingQuestion, setPendingQuestion] = useState<string | null>(null);
  const [sending, setSending] = useState(false);
  const [creatingSession, setCreatingSession] = useState(false);
  const [savingScope, setSavingScope] = useState(false);
  const [busyConversationId, setBusyConversationId] = useState<string | null>(null);

  const [errorBanner, setErrorBanner] = useState<{
    message: string;
    retryQuestion?: string;
  } | null>(null);
  const [liveTurnsByMessageId, setLiveTurnsByMessageId] = useState<
    Record<string, ChatTurnResponse>
  >({});
  const [selectedCitation, setSelectedCitation] = useState<CitationSourceMetadata | null>(null);

  const messagesEndRef = useRef<HTMLDivElement | null>(null);

  const loadConversations = useCallback(async (signal?: AbortSignal) => {
    setConversationsLoading(true);
    try {
      const res = await listConversations({ limit: 50, offset: 0, signal });
      setConversations(res.items);
      return res.items;
    } catch (err) {
      if ((err as Error).name !== "AbortError") {
        setErrorBanner({
          message:
            err instanceof Error
              ? err.message
              : "Failed to load conversation history.",
        });
      }
      return [];
    } finally {
      setConversationsLoading(false);
    }
  }, []);

  const loadDocuments = useCallback(async (signal?: AbortSignal) => {
    setDocumentsLoading(true);
    try {
      const res = await listDocuments({ limit: 100, offset: 0, signal });
      setDocuments(res.items);
    } catch {
      // Handled gracefully
    } finally {
      setDocumentsLoading(false);
    }
  }, []);

  const openConversation = useCallback(async (conversationId: string) => {
    setThreadLoading(true);
    setErrorBanner(null);
    setSelectedCitation(null);
    try {
      const detail = await getConversation(conversationId);
      setActiveConversation(detail);
      const nextScope = deriveInitialScope(detail.document_scope_ids, null);
      setScopeMode(nextScope.mode);
      setSelectedDocIds(nextScope.selectedIds);
    } catch (err) {
      setErrorBanner({
        message:
          err instanceof Error ? err.message : "Failed to load selected conversation.",
      });
    } finally {
      setThreadLoading(false);
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void loadDocuments(controller.signal);
    void loadConversations(controller.signal).then((items) => {
      if (controller.signal.aborted) return;
      if (initialConvoParamRef.current) {
        void openConversation(initialConvoParamRef.current);
        return;
      }
      if (!initialDocsParamRef.current && !initialQueryParam && items.length > 0) {
        void openConversation(items[0].id);
      }
    });
    return () => controller.abort();
  }, [loadDocuments, loadConversations, openConversation, initialQueryParam]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [activeConversation?.messages.length, pendingQuestion]);

  const handleCreateNewConversation = async () => {
    if (creatingSession) return;
    setCreatingSession(true);
    setErrorBanner(null);
    setSelectedCitation(null);

    try {
      const initialScopeIds = scopeMode === "selected" ? selectedDocIds : [];
      const created = await createConversation({
        title: "New Research Conversation",
        document_scope_ids: initialScopeIds,
      });
      setConversations((prev) => [created, ...prev]);
      setActiveConversation(created);
    } catch (err) {
      setErrorBanner({
        message: err instanceof Error ? err.message : "Failed to create a new conversation.",
      });
    } finally {
      setCreatingSession(false);
    }
  };

  const handleRenameConversation = async (conversationId: string, nextTitle: string) => {
    setBusyConversationId(conversationId);
    setErrorBanner(null);
    try {
      const updated = await updateConversation(conversationId, { title: nextTitle });
      setConversations((prev) =>
        prev.map((item) => (item.id === conversationId ? { ...item, ...updated } : item))
      );
      setActiveConversation((prev) =>
        prev && prev.id === conversationId ? { ...prev, ...updated } : prev
      );
    } catch (err) {
      setErrorBanner({
        message: err instanceof Error ? err.message : "Failed to rename conversation.",
      });
    } finally {
      setBusyConversationId(null);
    }
  };

  const handleDeleteConversation = async (conversationId: string) => {
    setBusyConversationId(conversationId);
    setErrorBanner(null);
    try {
      await deleteConversation(conversationId);
      setConversations((prev) => {
        const remaining = prev.filter((item) => item.id !== conversationId);
        if (activeConversation?.id === conversationId) {
          setActiveConversation(null);
          setSelectedCitation(null);
          if (remaining.length > 0) {
            void openConversation(remaining[0].id);
          }
        }
        return remaining;
      });
    } catch (err) {
      setErrorBanner({
        message: err instanceof Error ? err.message : "Failed to delete conversation.",
      });
    } finally {
      setBusyConversationId(null);
    }
  };

  const handleToggleDocument = (documentId: string) => {
    setScopeMode("selected");
    setSelectedDocIds((prev) =>
      prev.includes(documentId)
        ? prev.filter((id) => id !== documentId)
        : [...prev, documentId]
    );
  };

  const scopeDirty = useMemo(() => {
    if (!activeConversation || scopeMode === "empty") return false;
    const targetIds = scopeMode === "library" ? [] : [...selectedDocIds].sort();
    const savedIds = [...activeConversation.document_scope_ids].sort();
    if (targetIds.length !== savedIds.length) return true;
    return targetIds.some((id, index) => id !== savedIds[index]);
  }, [activeConversation, scopeMode, selectedDocIds]);

  const handleSaveConversationScope = async () => {
    if (!activeConversation || savingScope || scopeMode === "empty") return;
    setSavingScope(true);
    setErrorBanner(null);
    try {
      const nextIds = scopeMode === "library" ? [] : selectedDocIds;
      const updated = await updateConversation(activeConversation.id, {
        document_scope_ids: nextIds,
      });
      setActiveConversation((prev) =>
        prev ? { ...prev, document_scope_ids: updated.document_scope_ids } : prev
      );
      setConversations((prev) =>
        prev.map((item) =>
          item.id === updated.id
            ? { ...item, document_scope_ids: updated.document_scope_ids }
            : item
        )
      );
    } catch (err) {
      setErrorBanner({
        message: err instanceof Error ? err.message : "Failed to update paper selection.",
      });
    } finally {
      setSavingScope(false);
    }
  };

  const submitQuestionText = async (rawText: string) => {
    const trimmed = rawText.trim();
    if (!trimmed || sending) return;

    setSending(true);
    setErrorBanner(null);
    setSelectedCitation(null);
    setPendingQuestion(trimmed);
    setQuestion("");

    let targetConversation = activeConversation;

    try {
      if (!targetConversation) {
        const autoTitle = trimmed.length > 64 ? `${trimmed.slice(0, 61)}...` : trimmed;
        const created = await createConversation({
          title: autoTitle,
          document_scope_ids: scopeMode === "selected" ? selectedDocIds : [],
        });
        targetConversation = created;
        setActiveConversation(created);
        setConversations((prev) => [created, ...prev]);
      }

      const documentIdsPayload = resolveTurnDocumentIds(scopeMode, selectedDocIds);
      const strategy = readAdvancedRetrievalStrategy();
      const turn = await sendConversationMessage(targetConversation.id, {
        question: trimmed,
        document_ids: documentIdsPayload,
        retrieval_strategy: strategy,
        top_k: 10,
      });

      setLiveTurnsByMessageId((prev) => ({
        ...prev,
        [turn.assistant_message.id]: turn,
      }));

      setActiveConversation((prev) => {
        if (!prev || prev.id !== turn.conversation_id) return prev;
        return {
          ...prev,
          updated_at: turn.assistant_message.created_at,
          messages: [...prev.messages, turn.user_message, turn.assistant_message],
        };
      });

      void loadConversations();
    } catch (err) {
      setQuestion(trimmed);
      let message =
        err instanceof Error ? err.message : "Something went wrong while generating an answer.";
      if (err instanceof ApiError && err.status === 429) {
        message = "Too many requests right now. Please wait a moment and click Retry.";
      } else if (err instanceof ApiError && (err.status === 503 || err.status === 504)) {
        message = `${err.message} Please try again in a moment.`;
      }
      setErrorBanner({ message, retryQuestion: trimmed });
    } finally {
      setPendingQuestion(null);
      setSending(false);
    }
  };

  const handleFormSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    void submitQuestionText(question);
  };

  const handleInputKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      void submitQuestionText(question);
    }
  };

  const messages: MessageResponse[] = activeConversation?.messages ?? [];

  return (
    <div className="space-y-4">
      <PageHeader
        title="AI Assistant"
        description="Ask natural-language questions across your research papers with clickable citations."
        actions={
          <Link
            href="/library"
            className="rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-xs font-medium text-slate-700 shadow-sm hover:bg-slate-50"
          >
            Manage Papers
          </Link>
        }
      />

      <div className="grid gap-4 lg:grid-cols-[270px_minmax(0,1fr)]">
        <div className="h-[300px] lg:h-[calc(100vh-13.5rem)]">
          <ConversationSidebar
            conversations={conversations}
            activeConversationId={activeConversation?.id ?? null}
            loading={conversationsLoading}
            creating={creatingSession}
            busyConversationId={busyConversationId}
            onSelect={(id) => void openConversation(id)}
            onCreateNew={() => void handleCreateNewConversation()}
            onRefresh={() => void loadConversations()}
            onRename={handleRenameConversation}
            onDelete={handleDeleteConversation}
          />
        </div>

        <section className="flex min-h-[540px] flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm lg:h-[calc(100vh-13.5rem)]">
          <DocumentScopeBar
            documents={documents}
            documentsLoading={documentsLoading}
            scopeMode={scopeMode}
            selectedDocIds={selectedDocIds}
            hasActiveConversation={Boolean(activeConversation)}
            scopeDirty={scopeDirty}
            savingScope={savingScope}
            onChangeScopeMode={setScopeMode}
            onToggleDocument={handleToggleDocument}
            onSaveConversationScope={handleSaveConversationScope}
          />

          <div className="flex-1 space-y-4 overflow-y-auto bg-slate-50/50 p-4 sm:p-5">
            {threadLoading ? (
              <div className="space-y-4">
                {[1, 2].map((idx) => (
                  <div
                    key={idx}
                    className="h-28 animate-pulse rounded-xl border border-slate-200 bg-white"
                  />
                ))}
              </div>
            ) : messages.length === 0 && !pendingQuestion ? (
              <div className="flex h-full flex-col justify-center py-6">
                <EmptyState
                  icon={MessageSquare}
                  badgeText={activeConversation ? activeConversation.title : "New Conversation"}
                  title="Ask anything about your research papers"
                  description="Answers include clickable citations pointing directly to supporting quotes and page numbers."
                  compact
                  action={
                    <div className="flex max-w-xl flex-col gap-2 text-left">
                      <p className="text-center text-[11px] font-medium uppercase tracking-wider text-slate-400">
                        Try asking
                      </p>
                      {EXAMPLE_PROMPTS.map((prompt) => (
                        <button
                          key={prompt}
                          type="button"
                          onClick={() => setQuestion(prompt)}
                          className="flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3.5 py-2.5 text-left text-xs text-slate-700 transition-colors hover:border-indigo-300 hover:bg-indigo-50/40"
                        >
                          <Sparkles className="h-3.5 w-3.5 shrink-0 text-indigo-600" />
                          <span>{prompt}</span>
                        </button>
                      ))}
                    </div>
                  }
                />
              </div>
            ) : (
              <>
                {messages.map((msg) => (
                  <GroundedMessageCard
                    key={msg.id}
                    message={msg}
                    liveTurn={liveTurnsByMessageId[msg.id] ?? null}
                    selectedCitationId={selectedCitation?.citation_id ?? null}
                    onSelectCitation={setSelectedCitation}
                  />
                ))}

                {pendingQuestion ? (
                  <div className="space-y-4">
                    <div className="flex justify-end">
                      <div className="max-w-2xl rounded-2xl rounded-br-sm bg-indigo-600 px-4 py-3 text-sm text-white">
                        <p className="whitespace-pre-wrap leading-relaxed">{pendingQuestion}</p>
                      </div>
                    </div>
                    <div className="flex justify-start">
                      <div className="flex w-full max-w-xl items-center gap-3 rounded-2xl rounded-bl-sm border border-slate-200 bg-white px-4 py-4 text-xs text-slate-600 shadow-sm">
                        <Loader2 className="h-4 w-4 animate-spin text-indigo-600" />
                        <div>
                          <p className="font-semibold text-slate-900">
                            Reading your papers and verifying citations...
                          </p>
                          <p className="mt-0.5 text-[11px] text-slate-500">
                            This usually takes a few seconds.
                          </p>
                        </div>
                      </div>
                    </div>
                  </div>
                ) : null}
                <div ref={messagesEndRef} />
              </>
            )}
          </div>

          {errorBanner ? (
            <div className="mx-4 mb-3 flex flex-wrap items-center justify-between gap-3 rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs text-rose-800">
              <div className="flex items-center gap-2">
                <AlertCircle className="h-4 w-4 shrink-0 text-rose-600" />
                <span>{errorBanner.message}</span>
              </div>
              <div className="flex items-center gap-2">
                {errorBanner.retryQuestion ? (
                  <button
                    type="button"
                    disabled={sending}
                    onClick={() => void submitQuestionText(errorBanner.retryQuestion!)}
                    className="inline-flex items-center gap-1 rounded border border-rose-300 bg-white px-2.5 py-1 font-medium text-rose-700 hover:bg-rose-50 disabled:opacity-40"
                  >
                    <RotateCcw className="h-3 w-3" />
                    Retry
                  </button>
                ) : null}
                <button
                  type="button"
                  onClick={() => setErrorBanner(null)}
                  className="text-rose-700 hover:text-rose-900"
                >
                  Dismiss
                </button>
              </div>
            </div>
          ) : null}

          <form
            onSubmit={handleFormSubmit}
            className="border-t border-slate-200 bg-white p-3.5"
          >
            <div className="flex items-end gap-2.5">
              <div className="flex-1">
                <label htmlFor="research-question-input" className="sr-only">
                  Research question
                </label>
                <textarea
                  id="research-question-input"
                  rows={2}
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  onKeyDown={handleInputKeyDown}
                  maxLength={MAX_QUESTION_LENGTH}
                  disabled={sending}
                  placeholder="Ask a question about your research papers... (Press Enter to send)"
                  className="w-full resize-none rounded-xl border border-slate-300 bg-slate-50 px-3.5 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-500 focus:bg-white focus:outline-none disabled:opacity-60"
                />
                <div className="mt-1 flex items-center justify-between px-1 text-[11px] text-slate-400">
                  <span>
                    Searching:{" "}
                    {scopeMode === "library"
                      ? "Entire Library"
                      : scopeMode === "empty"
                        ? "No Papers Selected"
                        : `${selectedDocIds.length} selected ${
                            selectedDocIds.length === 1 ? "paper" : "papers"
                          }`}
                  </span>
                  <span>
                    {question.length}/{MAX_QUESTION_LENGTH}
                  </span>
                </div>
              </div>

              <button
                type="submit"
                disabled={sending || question.trim().length === 0}
                aria-label="Send question"
                className="mb-5 inline-flex h-10 shrink-0 items-center gap-1.5 rounded-xl bg-indigo-600 px-4 text-xs font-semibold text-white transition-colors hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-40"
              >
                {sending ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Send className="h-4 w-4" />
                )}
                Ask
              </button>
            </div>
          </form>
        </section>
      </div>

      <CitationDrawer
        citation={selectedCitation}
        onClose={() => setSelectedCitation(null)}
      />
    </div>
  );
}

export default function ResearchChatPage() {
  return (
    <Suspense
      fallback={
        <div className="flex items-center justify-center py-20 text-sm text-slate-500">
          <Loader2 className="mr-2 h-4 w-4 animate-spin text-indigo-600" />
          Loading AI Assistant...
        </div>
      }
    >
      <ChatWorkspace />
    </Suspense>
  );
}
