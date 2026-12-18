export interface DatabaseHealth {
  status: "healthy" | "unhealthy";
  connected: boolean;
  dialect: string;
  latency_ms: number | null;
  error: string | null;
}

export interface HealthResponse {
  status: "ok" | "degraded";
  service: string;
  version: string;
  environment: string;
  timestamp: string;
  database: DatabaseHealth;
}
