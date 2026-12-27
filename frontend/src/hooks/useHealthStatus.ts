"use client";

import {
  createContext,
  createElement,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { fetchHealthStatus } from "@/lib/api";
import {
  deriveConnectionStatus,
  getNextHealthPollDelayMs,
  WAKE_UP_WINDOW_MS,
  WAKING_THRESHOLD_MS,
} from "@/lib/healthUtils";
import type { HealthResponse } from "@/types/health";

export interface UseHealthStatusResult {
  health: HealthResponse | null;
  loading: boolean;
  error: string | null;
  waking: boolean;
  refresh: () => void;
}

const HealthContext = createContext<UseHealthStatusResult | null>(null);

function useHealthStatusState(): UseHealthStatusResult {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [waking, setWaking] = useState<boolean>(false);
  const [pollCycle, setPollCycle] = useState<number>(0);

  const healthRef = useRef<HealthResponse | null>(null);
  const requestIdRef = useRef<number>(0);
  const activeControllerRef = useRef<AbortController | null>(null);
  const inFlightRef = useRef<boolean>(false);
  const wakeStartRef = useRef<number | null>(null);
  const wakingTimerRef = useRef<number | null>(null);

  useEffect(() => {
    healthRef.current = health;
  }, [health]);

  const clearWakingTimer = useCallback(() => {
    if (wakingTimerRef.current !== null) {
      window.clearTimeout(wakingTimerRef.current);
      wakingTimerRef.current = null;
    }
  }, []);

  const load = useCallback(
    async (options?: { background?: boolean; force?: boolean }) => {
      if (inFlightRef.current && !options?.force) {
        return;
      }

      if (options?.force) {
        activeControllerRef.current?.abort();
        wakeStartRef.current = Date.now();
        setWaking(false);
        setError(null);
      }

      const requestId = ++requestIdRef.current;
      const controller = new AbortController();
      activeControllerRef.current = controller;
      inFlightRef.current = true;

      if (!healthRef.current && wakeStartRef.current === null) {
        wakeStartRef.current = Date.now();
      }

      clearWakingTimer();

      if (!options?.background) {
        setLoading(true);
      }

      if (!healthRef.current) {
        wakingTimerRef.current = window.setTimeout(() => {
          if (requestId === requestIdRef.current && !controller.signal.aborted) {
            setWaking(true);
          }
        }, WAKING_THRESHOLD_MS);
      }

      try {
        const data = await fetchHealthStatus(controller.signal);
        if (controller.signal.aborted || requestId !== requestIdRef.current) {
          return;
        }
        clearWakingTimer();
        inFlightRef.current = false;
        wakeStartRef.current = null;
        setHealth(data);
        setError(null);
        setWaking(false);
        setLoading(false);
        setPollCycle((c) => c + 1);
      } catch (err) {
        if (
          controller.signal.aborted ||
          requestId !== requestIdRef.current ||
          (err as Error).name === "AbortError"
        ) {
          return;
        }
        clearWakingTimer();
        inFlightRef.current = false;

        const errMsg = err instanceof Error ? err.message : "Backend unreachable";
        const elapsed =
          wakeStartRef.current !== null ? Date.now() - wakeStartRef.current : Infinity;
        const canKeepWaking = !healthRef.current && elapsed < WAKE_UP_WINDOW_MS;

        if (canKeepWaking) {
          setHealth(null);
          setError(errMsg);
          setWaking(true);
          setLoading(false);
        } else {
          wakeStartRef.current = null;
          setHealth(null);
          setError(errMsg);
          setWaking(false);
          setLoading(false);
        }
        setPollCycle((c) => c + 1);
      }
    },
    [clearWakingTimer]
  );

  useEffect(() => {
    void load();
    const handleOnline = () => {
      void load({ background: true });
    };
    window.addEventListener("online", handleOnline);
    return () => {
      window.removeEventListener("online", handleOnline);
      clearWakingTimer();
      activeControllerRef.current?.abort();
      inFlightRef.current = false;
    };
  }, [load, clearWakingTimer]);

  const statusKind = deriveConnectionStatus({ health, loading, error, waking }).kind;

  useEffect(() => {
    if (statusKind === "connecting" || inFlightRef.current) {
      return;
    }
    const delayMs = getNextHealthPollDelayMs(statusKind);
    const timer = window.setTimeout(() => {
      void load({ background: true });
    }, delayMs);
    return () => window.clearTimeout(timer);
  }, [statusKind, pollCycle, load]);

  const refresh = useCallback(() => {
    void load({ force: true });
  }, [load]);

  return { health, loading, error, waking, refresh };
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
