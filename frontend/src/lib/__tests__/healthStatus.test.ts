import assert from "node:assert/strict";
import test from "node:test";
import { fetchHealthStatus } from "../api";
import {
  deriveConnectionStatus,
  getNextHealthPollDelayMs,
  normalizeHealthResponse,
} from "../healthUtils";

test("HTTP 200 with status 'ok' and healthy database resolves to Online", async () => {
  const originalFetch = globalThis.fetch;
  globalThis.fetch = (async () =>
    new Response(
      JSON.stringify({
        status: "ok",
        service: "ResearchLens AI",
        version: "0.1.0",
        environment: "development",
        timestamp: "2026-12-18T16:22:42.928039Z",
        database: {
          status: "healthy",
          connected: true,
          dialect: "postgresql",
          latency_ms: 694.19,
          error: null,
        },
      }),
      { status: 200, headers: { "Content-Type": "application/json" } }
    )) as typeof fetch;

  try {
    const health = await fetchHealthStatus();
    const status = deriveConnectionStatus({ health, loading: false, error: null });
    assert.equal(status.kind, "online");
    assert.equal(status.label, "Online");
    assert.equal(getNextHealthPollDelayMs(status.kind), 30000);
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test("HTTP 200 with degraded dependencies resolves to Degraded rather than Offline", async () => {
  const originalFetch = globalThis.fetch;
  globalThis.fetch = (async () =>
    new Response(
      JSON.stringify({
        status: "degraded",
        service: "ResearchLens AI",
        version: "0.1.0",
        environment: "development",
        timestamp: "2026-12-18T16:22:42.928039Z",
        database: {
          status: "unhealthy",
          connected: false,
          dialect: "postgresql",
          latency_ms: null,
          error: "OperationalError",
        },
      }),
      { status: 200, headers: { "Content-Type": "application/json" } }
    )) as typeof fetch;

  try {
    const health = await fetchHealthStatus();
    const status = deriveConnectionStatus({ health, loading: false, error: null });
    assert.equal(status.kind, "degraded");
    assert.equal(status.label, "Degraded");
    assert.equal(getNextHealthPollDelayMs(status.kind), 10000);

    // Even if top-level status says ok while DB failed, mark Degraded (still not Offline).
    const partialDegraded = normalizeHealthResponse({
      status: "ok",
      database: { status: "unhealthy", connected: false },
    });
    assert.equal(
      deriveConnectionStatus({ health: partialDegraded, loading: false, error: null }).label,
      "Degraded"
    );
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test("Network failure resolves to Offline and recovers to Online on subsequent HTTP 200", async () => {
  const originalFetch = globalThis.fetch;
  let attempt = 0;

  globalThis.fetch = (async () => {
    attempt += 1;
    if (attempt === 1) {
      throw new TypeError("Failed to fetch");
    }
    return new Response(
      JSON.stringify({
        status: "ok",
        service: "ResearchLens AI",
        version: "0.1.0",
        environment: "production",
        timestamp: "2026-12-18T16:30:00Z",
        database: {
          status: "healthy",
          connected: true,
          dialect: "postgresql",
          latency_ms: 142.5,
          error: null,
        },
      }),
      { status: 200, headers: { "Content-Type": "application/json" } }
    );
  }) as typeof fetch;

  try {
    // 1. Initial network error -> Offline
    let health = null;
    let error: string | null = null;
    try {
      health = await fetchHealthStatus();
    } catch (err) {
      error = err instanceof Error ? err.message : "Backend unreachable";
    }
    const offlineState = deriveConnectionStatus({ health, loading: false, error });
    assert.equal(offlineState.kind, "offline");
    assert.equal(offlineState.label, "Offline");
    assert.equal(getNextHealthPollDelayMs(offlineState.kind), 15000);

    // 2. Subsequent poll succeeds -> clears error and recovers to Online
    health = await fetchHealthStatus();
    error = null;
    const recoveredState = deriveConnectionStatus({ health, loading: false, error });
    assert.equal(recoveredState.kind, "online");
    assert.equal(recoveredState.label, "Online");
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test("Background re-check preserves existing status instead of flashing Connecting...", () => {
  const initialConnecting = deriveConnectionStatus({
    health: null,
    loading: true,
    error: null,
  });
  assert.equal(initialConnecting.label, "Connecting...");

  const backgroundRefreshingOnline = deriveConnectionStatus({
    health: normalizeHealthResponse({
      status: "ok",
      database: { status: "healthy", connected: true },
    }),
    loading: true,
    error: null,
  });
  assert.equal(backgroundRefreshingOnline.label, "Online");
});

test("Cold-start waking state shows 'Waking up backend...' and transitions to Online or Offline", () => {
  const wakingInitial = deriveConnectionStatus({
    health: null,
    loading: true,
    error: null,
    waking: true,
  });
  assert.equal(wakingInitial.kind, "waking");
  assert.equal(wakingInitial.label, "Waking up backend...");
  assert.equal(wakingInitial.badgeTone, "warning");
  assert.equal(getNextHealthPollDelayMs(wakingInitial.kind), 5000);

  // Transient timeout/network error during wake-up window stays in waking state
  const wakingAfterTransientError = deriveConnectionStatus({
    health: null,
    loading: false,
    error: "Backend request timed out",
    waking: true,
  });
  assert.equal(wakingAfterTransientError.kind, "waking");
  assert.equal(wakingAfterTransientError.label, "Waking up backend...");

  // Once backend responds, transitions immediately to Online
  const onlineAfterWake = deriveConnectionStatus({
    health: normalizeHealthResponse({
      status: "ok",
      database: { status: "healthy", connected: true },
    }),
    loading: false,
    error: null,
    waking: false,
  });
  assert.equal(onlineAfterWake.kind, "online");
  assert.equal(onlineAfterWake.label, "Online");

  // Once wake-up window expires without success, transitions to Offline with slower poll
  const offlineAfterTimeout = deriveConnectionStatus({
    health: null,
    loading: false,
    error: "Backend request timed out",
    waking: false,
  });
  assert.equal(offlineAfterTimeout.kind, "offline");
  assert.equal(offlineAfterTimeout.label, "Offline");
  assert.equal(getNextHealthPollDelayMs(offlineAfterTimeout.kind), 15000);
});
