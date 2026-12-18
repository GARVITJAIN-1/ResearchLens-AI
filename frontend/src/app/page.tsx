"use client";

import {
  ArrowRight,
  BookOpen,
  CheckCircle2,
  FileText,
  GitCompareArrows,
  MessageSquareText,
  Search,
  Sparkles,
  UploadCloud,
} from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";
import { Badge } from "@/components/ui/Badge";
import { Card, CardContent, CardHeader } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { listConversations, listDocuments } from "@/lib/api";
import type { ConversationResponse } from "@/types/chat";
import type { DocumentItem } from "@/types/document";

function getSimplePaperStatus(doc: DocumentItem): {
  label: string;
  tone: "success" | "info" | "warning" | "danger" | "neutral";
} {
  if (doc.processing_status === "FAILED") return { label: "Failed", tone: "danger" };
  if (doc.processing_status === "NEEDS_OCR") return { label: "OCR Required", tone: "warning" };
  if (doc.processing_status === "UPLOADED" || doc.processing_status === "PROCESSING") {
    return { label: "Processing", tone: "info" };
  }
  if (doc.embedding_status === "PROCESSING") {
    return { label: "Processing", tone: "info" };
  }
  if (doc.embedding_status === "FAILED") {
    return { label: "Failed", tone: "danger" };
  }
  if (doc.processing_status === "COMPLETED") {
    return { label: "Ready", tone: "success" };
  }
  return { label: "Processing", tone: "neutral" };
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

export default function HomeDashboardPage() {
  const router = useRouter();
  const [question, setQuestion] = useState("");
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [totalDocs, setTotalDocs] = useState(0);
  const [completedDocs, setCompletedDocs] = useState(0);
  const [recentConversations, setRecentConversations] = useState<ConversationResponse[]>([]);
  const [totalConversations, setTotalConversations] = useState(0);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const controller = new AbortController();
    Promise.all([
      listDocuments({ limit: 20, offset: 0, signal: controller.signal }).catch(() => null),
      listConversations({ limit: 4, offset: 0, signal: controller.signal }).catch(() => null),
    ])
      .then(([docsRes, convRes]) => {
        if (docsRes) {
          setDocuments(docsRes.items);
          setTotalDocs(docsRes.pagination.total);
          setCompletedDocs(
            docsRes.items.filter((d) => d.processing_status === "COMPLETED").length
          );
        }
        if (convRes) {
          setRecentConversations(convRes.items);
          setTotalConversations(convRes.pagination.total);
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });

    return () => controller.abort();
  }, []);

  const handleAskSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const trimmed = question.trim();
    if (trimmed) {
      router.push(`/chat?q=${encodeURIComponent(trimmed)}`);
    } else {
      router.push("/chat");
    }
  };

  const recentDocs = documents.slice(0, 4);

  return (
    <div className="space-y-8">
      {/* Hero Section */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
        <div className="mx-auto max-w-3xl text-center">
          <Badge tone="info" className="mb-3">
            <Sparkles className="h-3 w-3" />
            AI Research Assistant
          </Badge>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900 sm:text-3xl">
            Your research, made simpler.
          </h1>
          <p className="mt-2.5 text-sm leading-relaxed text-slate-600 sm:text-base">
            Upload research papers, ask questions, discover insights and compare studies — all in
            one place.
          </p>

          <form onSubmit={handleAskSubmit} className="mt-6">
            <div className="flex flex-col gap-2 rounded-xl border border-slate-300 bg-slate-50 p-1.5 transition-colors focus-within:border-indigo-500 focus-within:bg-white focus-within:ring-2 focus-within:ring-indigo-500/15 sm:flex-row sm:items-center">
              <div className="flex flex-1 items-center gap-2.5 px-3 py-1.5">
                <Search className="h-4 w-4 shrink-0 text-slate-400" />
                <label htmlFor="home-question-input" className="sr-only">
                  Ask a research question
                </label>
                <input
                  id="home-question-input"
                  type="text"
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  placeholder="What would you like to understand from your research?"
                  className="w-full bg-transparent text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none"
                />
              </div>
              <button
                type="submit"
                className="inline-flex shrink-0 items-center justify-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2.5 text-xs font-semibold text-white transition-colors hover:bg-indigo-700"
              >
                Ask Assistant
                <ArrowRight className="h-3.5 w-3.5" />
              </button>
            </div>
          </form>

          <div className="mt-5 flex flex-wrap items-center justify-center gap-2.5">
            <Link
              href="/library"
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-xs font-medium text-slate-700 transition-colors hover:border-slate-300 hover:bg-slate-50"
            >
              <UploadCloud className="h-3.5 w-3.5 text-indigo-600" />
              Upload Research Papers
            </Link>
            <Link
              href="/chat"
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-xs font-medium text-slate-700 transition-colors hover:border-slate-300 hover:bg-slate-50"
            >
              <MessageSquareText className="h-3.5 w-3.5 text-indigo-600" />
              Ask AI Assistant
            </Link>
            <Link
              href="/compare"
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-xs font-medium text-slate-700 transition-colors hover:border-slate-300 hover:bg-slate-50"
            >
              <GitCompareArrows className="h-3.5 w-3.5 text-indigo-600" />
              Compare Papers
            </Link>
          </div>
        </div>
      </section>

      {/* Simple Summary Stats */}
      <section className="grid gap-4 sm:grid-cols-3">
        <Card className="p-5">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs font-medium text-slate-500">Uploaded Papers</p>
              <p className="mt-1 text-2xl font-semibold text-slate-900">
                {loading ? "—" : totalDocs}
              </p>
            </div>
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600">
              <FileText className="h-4 w-4" />
            </div>
          </div>
        </Card>

        <Card className="p-5">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs font-medium text-slate-500">Completed Papers</p>
              <p className="mt-1 text-2xl font-semibold text-slate-900">
                {loading ? "—" : completedDocs}
              </p>
            </div>
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-emerald-50 text-emerald-600">
              <CheckCircle2 className="h-4 w-4" />
            </div>
          </div>
        </Card>

        <Card className="p-5">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs font-medium text-slate-500">Conversations</p>
              <p className="mt-1 text-2xl font-semibold text-slate-900">
                {loading ? "—" : totalConversations}
              </p>
            </div>
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-slate-100 text-slate-600">
              <MessageSquareText className="h-4 w-4" />
            </div>
          </div>
        </Card>
      </section>

      {!loading && totalDocs === 0 ? (
        <EmptyState
          icon={BookOpen}
          title="Your research workspace starts here."
          description="Upload your first research paper to begin exploring."
          action={
            <Link
              href="/library"
              className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700"
            >
              <UploadCloud className="h-4 w-4" />
              Upload Paper
            </Link>
          }
        />
      ) : (
        <section className="grid gap-6 lg:grid-cols-2">
          <Card>
            <CardHeader
              title="Recent Papers"
              description="Recently added research papers in your library"
              action={
                <Link
                  href="/library"
                  className="inline-flex items-center gap-1 text-xs font-medium text-indigo-600 hover:text-indigo-700"
                >
                  Open My Library
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              }
            />
            <CardContent>
              {recentDocs.length === 0 ? (
                <p className="py-6 text-center text-xs text-slate-500">
                  {loading ? "Loading your papers..." : "No papers uploaded yet."}
                </p>
              ) : (
                <div className="space-y-2.5">
                  {recentDocs.map((doc) => {
                    const status = getSimplePaperStatus(doc);
                    return (
                      <Link
                        key={doc.id}
                        href="/library"
                        className="flex items-center justify-between gap-3 rounded-lg border border-slate-200 bg-slate-50/60 px-3.5 py-2.5 transition-colors hover:border-slate-300 hover:bg-slate-50"
                      >
                        <div className="min-w-0">
                          <p className="truncate text-xs font-semibold text-slate-900">
                            {doc.title || doc.original_filename}
                          </p>
                          <p className="mt-0.5 truncate text-[11px] text-slate-500">
                            {doc.authors && doc.authors.length > 0
                              ? doc.authors.join(", ")
                              : doc.original_filename}
                            {doc.publication_year ? ` • ${doc.publication_year}` : ""}
                          </p>
                        </div>
                        <Badge tone={status.tone}>{status.label}</Badge>
                      </Link>
                    );
                  })}
                </div>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader
              title="Recent Conversations"
              description="Continue asking questions where you left off"
              action={
                <Link
                  href="/chat"
                  className="inline-flex items-center gap-1 text-xs font-medium text-indigo-600 hover:text-indigo-700"
                >
                  Open AI Assistant
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              }
            />
            <CardContent className="space-y-4">
              {recentConversations.length === 0 ? (
                <EmptyState
                  compact
                  icon={MessageSquareText}
                  title="No conversations yet"
                  description="Ask a question above or open the AI Assistant to start your first Q&A session."
                  action={
                    <Link
                      href="/chat"
                      className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-indigo-700"
                    >
                      Start a Conversation
                    </Link>
                  }
                />
              ) : (
                <div className="space-y-2">
                  {recentConversations.map((convo) => (
                    <Link
                      key={convo.id}
                      href={`/chat?c=${encodeURIComponent(convo.id)}`}
                      className="flex items-center justify-between gap-3 rounded-lg border border-slate-200 bg-slate-50/60 px-3.5 py-2.5 transition-colors hover:border-slate-300 hover:bg-slate-50"
                    >
                      <div className="min-w-0">
                        <p className="truncate text-xs font-semibold text-slate-900">
                          {convo.title}
                        </p>
                        <p className="mt-0.5 text-[11px] text-slate-500">
                          {convo.document_scope_ids.length > 0
                            ? `${convo.document_scope_ids.length} selected paper${
                                convo.document_scope_ids.length === 1 ? "" : "s"
                              }`
                            : "Entire Library"}
                        </p>
                      </div>
                      <span className="shrink-0 text-[11px] text-slate-400">
                        {formatShortDate(convo.updated_at)}
                      </span>
                    </Link>
                  ))}
                </div>
              )}

              <div className="flex items-center justify-between rounded-lg border border-indigo-100 bg-indigo-50/70 px-3.5 py-3">
                <div className="min-w-0 pr-3">
                  <p className="text-xs font-semibold text-slate-900">
                    Compare two studies side by side
                  </p>
                  <p className="mt-0.5 text-[11px] text-slate-600">
                    Review methodologies, datasets, findings, and limitations with citations.
                  </p>
                </div>
                <Link
                  href="/compare"
                  className="inline-flex shrink-0 items-center gap-1 rounded-lg bg-white px-3 py-1.5 text-xs font-semibold text-indigo-700 shadow-sm ring-1 ring-indigo-200 hover:bg-indigo-50"
                >
                  Compare
                  <ArrowRight className="h-3 w-3" />
                </Link>
              </div>
            </CardContent>
          </Card>
        </section>
      )}

      {/* Simple Getting Started Guide */}
      <section className="rounded-xl border border-slate-200 bg-white p-5">
        <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
          How ResearchLens AI works
        </h2>
        <div className="mt-3 grid gap-4 sm:grid-cols-3">
          <div className="flex items-start gap-3">
            <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-indigo-50 text-xs font-semibold text-indigo-700">
              1
            </span>
            <div>
              <p className="text-xs font-semibold text-slate-900">Upload PDFs</p>
              <p className="mt-0.5 text-xs text-slate-500">
                Add papers to My Library and wait until their status is Ready.
              </p>
            </div>
          </div>
          <div className="flex items-start gap-3">
            <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-indigo-50 text-xs font-semibold text-indigo-700">
              2
            </span>
            <div>
              <p className="text-xs font-semibold text-slate-900">Ask with Citations</p>
              <p className="mt-0.5 text-xs text-slate-500">
                Query your whole library or selected papers and inspect source excerpts.
              </p>
            </div>
          </div>
          <div className="flex items-start gap-3">
            <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-indigo-50 text-xs font-semibold text-indigo-700">
              3
            </span>
            <div>
              <p className="text-xs font-semibold text-slate-900">Compare Studies</p>
              <p className="mt-0.5 text-xs text-slate-500">
                Pick any two papers to align methods, datasets, results, and limitations.
              </p>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
