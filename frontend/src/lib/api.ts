import type { AnalyticsOverviewResponse } from "../types/analytics";
import type {
  ChatTurnRequest,
  ChatTurnResponse,
  ConversationCreateRequest,
  ConversationDeleteResponse,
  ConversationListResponse,
  ConversationResponse,
  ConversationUpdateRequest,
} from "../types/chat";
import type { CompareRequest, CompareResponse } from "../types/compare";
import type {
  DocumentChunkListResponse,
  DocumentDeleteResponse,
  DocumentItem,
  DocumentListResponse,
  DocumentUploadResponse,
  ProcessingStatus,
} from "../types/document";
import type {
  CollectionsListResponse,
  DocumentEmbeddingStatus,
  EmbeddingModelsResponse,
  EmbeddingOperationResponse,
  EmbeddingServiceStatusResponse,
} from "../types/embedding";
import type { HealthResponse } from "../types/health";
import { normalizeHealthResponse } from "./healthUtils";

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/+$/, "") || "http://localhost:8000";

const HEALTH_TIMEOUT_MS = 25000;
const CHAT_TIMEOUT_MS = 65000;

interface ApiErrorPayload {
  error?: {
    code?: string;
    message?: string;
    details?: unknown;
  };
  detail?: string;
}

export class ApiError extends Error {
  readonly status: number;
  readonly code?: string;
  readonly details?: unknown;

  constructor(message: string, status: number, code?: string, details?: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

export async function parseApiError(response: Response, fallback: string): Promise<ApiError> {
  try {
    const data = (await response.json()) as ApiErrorPayload;
    if (data.error?.message) {
      return new ApiError(
        data.error.message,
        response.status,
        data.error.code,
        data.error.details
      );
    }
    if (data.detail) {
      return new ApiError(data.detail, response.status);
    }
  } catch {
    // Fall through to status text
  }
  return new ApiError(`${fallback} (HTTP ${response.status})`, response.status);
}

async function parseErrorMessage(response: Response, fallback: string): Promise<string> {
  const err = await parseApiError(response, fallback);
  return err.message;
}

export async function fetchHealthStatus(signal?: AbortSignal): Promise<HealthResponse> {
  const timeoutController = new AbortController();
  const timeoutId = setTimeout(() => timeoutController.abort(), HEALTH_TIMEOUT_MS);

  const onParentAbort = () => timeoutController.abort();
  signal?.addEventListener("abort", onParentAbort, { once: true });

  try {
    const response = await fetch(`${API_BASE_URL}/api/health`, {
      method: "GET",
      headers: {
        Accept: "application/json",
      },
      cache: "no-store",
      signal: timeoutController.signal,
    });

    if (!response.ok) {
      throw new Error(`Health check failed with status ${response.status}`);
    }

    return normalizeHealthResponse(await response.json());
  } catch (err) {
    if ((err as Error).name === "AbortError" && !signal?.aborted) {
      throw new Error("Backend request timed out");
    }
    throw err;
  } finally {
    clearTimeout(timeoutId);
    signal?.removeEventListener("abort", onParentAbort);
  }
}

export async function listDocuments(params?: {
  limit?: number;
  offset?: number;
  status?: ProcessingStatus | "";
  search?: string;
  signal?: AbortSignal;
}): Promise<DocumentListResponse> {
  const query = new URLSearchParams();
  if (params?.limit !== undefined) query.set("limit", String(params.limit));
  if (params?.offset !== undefined) query.set("offset", String(params.offset));
  if (params?.status) query.set("status", params.status);
  if (params?.search?.trim()) query.set("search", params.search.trim());

  const qs = query.toString();
  const response = await fetch(`${API_BASE_URL}/api/documents${qs ? `?${qs}` : ""}`, {
    method: "GET",
    headers: { Accept: "application/json" },
    cache: "no-store",
    signal: params?.signal,
  });

  if (!response.ok) {
    throw new Error(await parseErrorMessage(response, "Failed to load documents"));
  }
  return (await response.json()) as DocumentListResponse;
}

export async function getDocument(
  documentId: string,
  signal?: AbortSignal
): Promise<DocumentItem> {
  const response = await fetch(`${API_BASE_URL}/api/documents/${documentId}`, {
    method: "GET",
    headers: { Accept: "application/json" },
    cache: "no-store",
    signal,
  });

  if (!response.ok) {
    throw new Error(await parseErrorMessage(response, "Failed to fetch document details"));
  }
  return (await response.json()) as DocumentItem;
}

export async function getDocumentChunks(
  documentId: string,
  params?: { limit?: number; offset?: number; pageNumber?: number; signal?: AbortSignal }
): Promise<DocumentChunkListResponse> {
  const query = new URLSearchParams();
  if (params?.limit !== undefined) query.set("limit", String(params.limit));
  if (params?.offset !== undefined) query.set("offset", String(params.offset));
  if (params?.pageNumber !== undefined) query.set("page_number", String(params.pageNumber));

  const qs = query.toString();
  const response = await fetch(
    `${API_BASE_URL}/api/documents/${documentId}/chunks${qs ? `?${qs}` : ""}`,
    {
      method: "GET",
      headers: { Accept: "application/json" },
      cache: "no-store",
      signal: params?.signal,
    }
  );

  if (!response.ok) {
    throw new Error(await parseErrorMessage(response, "Failed to fetch document chunks"));
  }
  return (await response.json()) as DocumentChunkListResponse;
}

export function uploadDocuments(
  files: File[],
  options?: {
    chunkSize?: number;
    chunkOverlap?: number;
    onProgress?: (percent: number) => void;
  }
): Promise<DocumentUploadResponse> {
  return new Promise((resolve, reject) => {
    const formData = new FormData();
    for (const file of files) {
      formData.append("files", file);
    }

    const query = new URLSearchParams();
    if (options?.chunkSize !== undefined) query.set("chunk_size", String(options.chunkSize));
    if (options?.chunkOverlap !== undefined) {
      query.set("chunk_overlap", String(options.chunkOverlap));
    }
    const qs = query.toString();

    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${API_BASE_URL}/api/documents/upload${qs ? `?${qs}` : ""}`);
    xhr.setRequestHeader("Accept", "application/json");

    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable && options?.onProgress) {
        const pct = Math.min(100, Math.round((event.loaded / event.total) * 100));
        options.onProgress(pct);
      }
    };

    xhr.onload = () => {
      try {
        const parsed = JSON.parse(xhr.responseText || "{}") as DocumentUploadResponse &
          ApiErrorPayload;
        if (xhr.status >= 200 && xhr.status < 300) {
          resolve(parsed);
          return;
        }
        const message =
          parsed.error?.message ||
          parsed.detail ||
          `Upload failed with status ${xhr.status}`;
        reject(new Error(message));
      } catch {
        reject(new Error(`Upload failed with status ${xhr.status}`));
      }
    };

    xhr.onerror = () => {
      reject(new Error("Network error while uploading PDFs to the backend."));
    };

    xhr.send(formData);
  });
}

export async function deleteDocument(documentId: string): Promise<DocumentDeleteResponse> {
  const response = await fetch(`${API_BASE_URL}/api/documents/${documentId}`, {
    method: "DELETE",
    headers: { Accept: "application/json" },
  });

  if (!response.ok) {
    throw new Error(await parseErrorMessage(response, "Failed to delete document"));
  }
  return (await response.json()) as DocumentDeleteResponse;
}

export async function reprocessDocument(
  documentId: string,
  options?: { chunkSize?: number; chunkOverlap?: number }
): Promise<DocumentItem> {
  const hasBody =
    options?.chunkSize !== undefined || options?.chunkOverlap !== undefined;
  const response = await fetch(`${API_BASE_URL}/api/documents/${documentId}/reprocess`, {
    method: "POST",
    headers: {
      Accept: "application/json",
      ...(hasBody ? { "Content-Type": "application/json" } : {}),
    },
    ...(hasBody
      ? {
          body: JSON.stringify({
            chunk_size: options?.chunkSize,
            chunk_overlap: options?.chunkOverlap,
          }),
        }
      : {}),
  });

  if (!response.ok) {
    throw new Error(await parseErrorMessage(response, "Failed to reprocess document"));
  }
  return (await response.json()) as DocumentItem;
}

export async function getEmbeddingModels(
  signal?: AbortSignal
): Promise<EmbeddingModelsResponse> {
  const response = await fetch(`${API_BASE_URL}/api/embeddings/models`, {
    method: "GET",
    headers: { Accept: "application/json" },
    cache: "no-store",
    signal,
  });
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response, "Failed to fetch embedding models"));
  }
  return (await response.json()) as EmbeddingModelsResponse;
}

export async function getEmbeddingServiceStatus(
  signal?: AbortSignal
): Promise<EmbeddingServiceStatusResponse> {
  const response = await fetch(`${API_BASE_URL}/api/embeddings/status`, {
    method: "GET",
    headers: { Accept: "application/json" },
    cache: "no-store",
    signal,
  });
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response, "Failed to fetch embedding status"));
  }
  return (await response.json()) as EmbeddingServiceStatusResponse;
}

export async function getQdrantCollections(
  signal?: AbortSignal
): Promise<CollectionsListResponse> {
  const response = await fetch(`${API_BASE_URL}/api/embeddings/collections`, {
    method: "GET",
    headers: { Accept: "application/json" },
    cache: "no-store",
    signal,
  });
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response, "Failed to fetch Qdrant collections"));
  }
  return (await response.json()) as CollectionsListResponse;
}

export async function generateDocumentEmbeddings(
  documentId: string,
  modelName?: string
): Promise<EmbeddingOperationResponse> {
  const response = await fetch(
    `${API_BASE_URL}/api/embeddings/documents/${documentId}/generate`,
    {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ model_name: modelName ?? null }),
    }
  );
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response, "Failed to generate embeddings"));
  }
  return (await response.json()) as EmbeddingOperationResponse;
}

export async function rebuildDocumentEmbeddings(
  documentId: string,
  modelName?: string
): Promise<EmbeddingOperationResponse> {
  const response = await fetch(
    `${API_BASE_URL}/api/embeddings/documents/${documentId}/rebuild`,
    {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ model_name: modelName ?? null }),
    }
  );
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response, "Failed to rebuild embeddings"));
  }
  return (await response.json()) as EmbeddingOperationResponse;
}

export async function getDocumentEmbeddingStatus(
  documentId: string,
  signal?: AbortSignal
): Promise<DocumentEmbeddingStatus> {
  const response = await fetch(
    `${API_BASE_URL}/api/embeddings/documents/${documentId}/status`,
    {
      method: "GET",
      headers: { Accept: "application/json" },
      cache: "no-store",
      signal,
    }
  );
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response, "Failed to fetch embedding status"));
  }
  return (await response.json()) as DocumentEmbeddingStatus;
}

// ---------------------------------------------------------------------------
// Phase 9.5 Conversation & Grounded RAG Chat Endpoints
// ---------------------------------------------------------------------------

export async function createConversation(
  payload: ConversationCreateRequest = {},
  signal?: AbortSignal
): Promise<ConversationResponse> {
  const response = await fetch(`${API_BASE_URL}/api/conversations`, {
    method: "POST",
    headers: {
      Accept: "application/json",
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      title: payload.title,
      document_scope_ids: payload.document_scope_ids ?? [],
    }),
    signal,
  });
  if (!response.ok) {
    throw await parseApiError(response, "Failed to create conversation");
  }
  return (await response.json()) as ConversationResponse;
}

export async function listConversations(params?: {
  limit?: number;
  offset?: number;
  signal?: AbortSignal;
}): Promise<ConversationListResponse> {
  const searchParams = new URLSearchParams();
  if (params?.limit !== undefined) searchParams.set("limit", String(params.limit));
  if (params?.offset !== undefined) searchParams.set("offset", String(params.offset));
  const query = searchParams.toString();

  const response = await fetch(
    `${API_BASE_URL}/api/conversations${query ? `?${query}` : ""}`,
    {
      method: "GET",
      headers: { Accept: "application/json" },
      cache: "no-store",
      signal: params?.signal,
    }
  );
  if (!response.ok) {
    throw await parseApiError(response, "Failed to load conversations");
  }
  return (await response.json()) as ConversationListResponse;
}

export async function getConversation(
  conversationId: string,
  signal?: AbortSignal
): Promise<ConversationResponse> {
  const response = await fetch(`${API_BASE_URL}/api/conversations/${conversationId}`, {
    method: "GET",
    headers: { Accept: "application/json" },
    cache: "no-store",
    signal,
  });
  if (!response.ok) {
    throw await parseApiError(response, "Failed to fetch conversation");
  }
  return (await response.json()) as ConversationResponse;
}

export async function updateConversation(
  conversationId: string,
  payload: ConversationUpdateRequest,
  signal?: AbortSignal
): Promise<ConversationResponse> {
  const body: ConversationUpdateRequest = {};
  if (payload.title !== undefined) {
    body.title = payload.title;
  }
  if (payload.document_scope_ids !== undefined) {
    body.document_scope_ids = payload.document_scope_ids;
  }

  const response = await fetch(`${API_BASE_URL}/api/conversations/${conversationId}`, {
    method: "PATCH",
    headers: {
      Accept: "application/json",
      "Content-Type": "application/json",
    },
    body: JSON.stringify(body),
    signal,
  });
  if (!response.ok) {
    throw await parseApiError(response, "Failed to update conversation");
  }
  return (await response.json()) as ConversationResponse;
}

export async function deleteConversation(
  conversationId: string,
  signal?: AbortSignal
): Promise<ConversationDeleteResponse> {
  const response = await fetch(`${API_BASE_URL}/api/conversations/${conversationId}`, {
    method: "DELETE",
    headers: { Accept: "application/json" },
    signal,
  });
  if (!response.ok) {
    throw await parseApiError(response, "Failed to delete conversation");
  }
  return (await response.json()) as ConversationDeleteResponse;
}

export async function sendConversationMessage(
  conversationId: string,
  payload: ChatTurnRequest,
  signal?: AbortSignal
): Promise<ChatTurnResponse> {
  const timeoutController = new AbortController();
  const timeoutId = setTimeout(() => timeoutController.abort(), CHAT_TIMEOUT_MS);

  const onParentAbort = () => timeoutController.abort();
  signal?.addEventListener("abort", onParentAbort, { once: true });

  try {
    const requestBody: ChatTurnRequest = {
      question: payload.question,
      // Explicitly preserve `[]` vs `null` vs `undefined`.
      document_ids: payload.document_ids === undefined ? null : payload.document_ids,
      retrieval_strategy: payload.retrieval_strategy ?? null,
      top_k: payload.top_k ?? 10,
    };

    const response = await fetch(
      `${API_BASE_URL}/api/conversations/${conversationId}/messages`,
      {
        method: "POST",
        headers: {
          Accept: "application/json",
          "Content-Type": "application/json",
        },
        body: JSON.stringify(requestBody),
        signal: timeoutController.signal,
      }
    );
    if (!response.ok) {
      throw await parseApiError(response, "Failed to generate grounded answer");
    }
    return (await response.json()) as ChatTurnResponse;
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") {
      if (signal?.aborted) {
        throw err;
      }
      throw new ApiError(
        "Grounded answer request timed out. Please retry.",
        504,
        "CLIENT_TIMEOUT"
      );
    }
    throw err;
  } finally {
    clearTimeout(timeoutId);
    signal?.removeEventListener("abort", onParentAbort);
  }
}

export async function comparePapers(
  payload: CompareRequest,
  signal?: AbortSignal
): Promise<CompareResponse> {
  const timeoutController = new AbortController();
  const timeoutId = setTimeout(() => timeoutController.abort(), CHAT_TIMEOUT_MS);

  const onParentAbort = () => timeoutController.abort();
  signal?.addEventListener("abort", onParentAbort, { once: true });

  try {
    const response = await fetch(`${API_BASE_URL}/api/compare`, {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        paper_1_id: payload.paper_1_id,
        paper_2_id: payload.paper_2_id,
        dimension: payload.dimension,
        retrieval_strategy: payload.retrieval_strategy ?? "hybrid",
        top_k: payload.top_k ?? 10,
      }),
      signal: timeoutController.signal,
    });
    if (!response.ok) {
      throw await parseApiError(response, "Failed to compare selected papers");
    }
    return (await response.json()) as CompareResponse;
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") {
      if (signal?.aborted) {
        throw err;
      }
      throw new ApiError(
        "Paper comparison request timed out. Please retry.",
        504,
        "CLIENT_TIMEOUT"
      );
    }
    throw err;
  } finally {
    clearTimeout(timeoutId);
    signal?.removeEventListener("abort", onParentAbort);
  }
}

export async function fetchAnalyticsOverview(
  signal?: AbortSignal
): Promise<AnalyticsOverviewResponse> {
  const response = await fetch(`${API_BASE_URL}/api/analytics`, {
    method: "GET",
    headers: { Accept: "application/json" },
    cache: "no-store",
    signal,
  });
  if (!response.ok) {
    throw await parseApiError(response, "Failed to load research analytics");
  }
  return (await response.json()) as AnalyticsOverviewResponse;
}
