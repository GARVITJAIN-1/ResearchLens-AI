import type { HealthResponse } from "../types/health";

export type ConnectionStatusKind = "connecting" | "waking" | "online" | "degraded" | "offline";

export interface ConnectionStatusInfo {
  kind: ConnectionStatusKind;
  label: "Connecting..." | "Waking up backend..." | "Online" | "Degraded" | "Offline";
  dotClass: string;
  badgeTone: "neutral" | "success" | "warning" | "danger";
}

export interface HealthStateInput {
  health: HealthResponse | null;
  loading: boolean;
  error: string | null;
  waking?: boolean;
}

export const WAKING_THRESHOLD_MS = 2500;
export const WAKE_UP_WINDOW_MS = 90000;

const HEALTHY_BACKEND_STATUSES = new Set(["ok", "healthy"]);

export function normalizeHealthResponse(raw: unknown): HealthResponse {
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) {
    throw new Error("Invalid health response payload");
  }

  const record = raw as Record<string, unknown>;
  const rawStatus = typeof record.status === "string" ? record.status.trim().toLowerCase() : "";
  if (!rawStatus) {
    throw new Error("Health response is missing a valid status field");
  }

  const dbRaw =
    record.database && typeof record.database === "object" && !Array.isArray(record.database)
      ? (record.database as Record<string, unknown>)
      : null;

  const dbStatusRaw =
    dbRaw && typeof dbRaw.status === "string" ? dbRaw.status.trim().toLowerCase() : "unhealthy";
  const dbConnected = dbRaw && typeof dbRaw.connected === "boolean" ? dbRaw.connected : false;

  return {
    status: rawStatus === "ok" || rawStatus === "healthy" ? "ok" : "degraded",
    service: typeof record.service === "string" ? record.service : "ResearchLens AI",
    version: typeof record.version === "string" ? record.version : "",
    environment: typeof record.environment === "string" ? record.environment : "",
    timestamp: typeof record.timestamp === "string" ? record.timestamp : "",
    database: {
      status: dbStatusRaw === "healthy" || dbStatusRaw === "ok" ? "healthy" : "unhealthy",
      connected: dbConnected,
      dialect: dbRaw && typeof dbRaw.dialect === "string" ? dbRaw.dialect : "postgresql",
      latency_ms:
        dbRaw && typeof dbRaw.latency_ms === "number" ? dbRaw.latency_ms : null,
      error: dbRaw && typeof dbRaw.error === "string" ? dbRaw.error : null,
    },
  };
}

export function deriveConnectionStatus({
  health,
  loading,
  error,
  waking = false,
}: HealthStateInput): ConnectionStatusInfo {
  if (waking && !health) {
    return {
      kind: "waking",
      label: "Waking up backend...",
      dotClass: "bg-amber-500 animate-pulse",
      badgeTone: "warning",
    };
  }

  if (loading && !health && !error) {
    return {
      kind: "connecting",
      label: "Connecting...",
      dotClass: "bg-slate-400 animate-pulse",
      badgeTone: "neutral",
    };
  }

  if (error || !health) {
    return {
      kind: "offline",
      label: "Offline",
      dotClass: "bg-rose-500",
      badgeTone: "danger",
    };
  }

  const normalizedStatus = String(health.status ?? "").trim().toLowerCase();
  const isBackendHealthy = HEALTHY_BACKEND_STATUSES.has(normalizedStatus);
  const isDatabaseHealthy =
    health.database?.connected !== false &&
    String(health.database?.status ?? "healthy").trim().toLowerCase() !== "unhealthy";

  if (isBackendHealthy && isDatabaseHealthy) {
    return {
      kind: "online",
      label: "Online",
      dotClass: "bg-emerald-500",
      badgeTone: "success",
    };
  }

  return {
    kind: "degraded",
    label: "Degraded",
    dotClass: "bg-amber-500",
    badgeTone: "warning",
  };
}

export function getNextHealthPollDelayMs(kind: ConnectionStatusKind): number {
  switch (kind) {
    case "waking":
      return 5000;
    case "offline":
      return 15000;
    case "degraded":
      return 10000;
    case "online":
      return 30000;
    case "connecting":
    default:
      return 5000;
  }
}
