"use client";

import {
  createContext,
  createElement,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import { fetchHealthStatus } from "@/lib/api";
import type { HealthResponse } from "@/types/health";

export interface UseHealthStatusResult {
  health: HealthResponse | null;
  loading: boolean;
  error: string | null;
  refresh: () => void;
}

const HealthContext = createContext<UseHealthStatusResult | null>(null);

function useHealthStatusState(): UseHealthStatusResult {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async (signal?: AbortSignal) => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchHealthStatus(signal);
      setHealth(data);
    } catch (err) {
      if ((err as Error).name === "AbortError") return;
      setHealth(null);
      setError(err instanceof Error ? err.message : "Backend unreachable");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void load(controller.signal);
    return () => controller.abort();
  }, [load]);

  const refresh = useCallback(() => {
    void load();
  }, [load]);

  return { health, loading, error, refresh };
}

export function HealthProvider({ children }: { children: ReactNode }) {
  const value = useHealthStatusState();
  return createElement(HealthContext.Provider, { value }, children);
}

export function useHealthStatus(): UseHealthStatusResult {
  const shared = useContext(HealthContext);
  if (!shared) {
    throw new Error("useHealthStatus must be used within a HealthProvider");
  }
  return shared;
}
