"use client";

import { useCallback, useEffect, useRef, useState } from "react";

/** Fetch JSON now and every `intervalMs` while `active`; `refresh()` fetches immediately. */
export function usePoll<T>(url: string | null, intervalMs: number, active = true) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const urlRef = useRef(url);

  useEffect(() => {
    urlRef.current = url;
  }, [url]);

  const refresh = useCallback(async () => {
    if (!urlRef.current) return;
    try {
      const response = await fetch(urlRef.current, { cache: "no-store" });
      const body = await response.json();
      if (!response.ok) {
        setError(body.error ?? `HTTP ${response.status}`);
      } else {
        setData(body as T);
        setError(null);
      }
    } catch (caught) {
      setError((caught as Error).message);
    }
  }, []);

  useEffect(() => {
    if (!url) return;
    urlRef.current = url; // effects run in order, but be explicit for the first fetch
    void refresh();
    if (!active) return;
    const timer = setInterval(() => void refresh(), intervalMs);
    return () => clearInterval(timer);
  }, [url, intervalMs, active, refresh]);

  return { data, error, refresh };
}

export async function postJson<T = Record<string, unknown>>(url: string, body: unknown): Promise<{ ok: boolean; data: T }> {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = (await response.json().catch(() => ({}))) as T;
  return { ok: response.ok, data };
}

/** Poll a background op until it finishes. */
export async function waitForOp(op: string, timeoutMs = 600_000): Promise<{ status: string; output?: string[]; resultData?: unknown }> {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    const response = await fetch(`/api/ops/${op}`, { cache: "no-store" });
    if (response.ok) {
      const status = await response.json();
      if (status.status !== "running") return status;
    }
    await new Promise((resolve) => setTimeout(resolve, 1000));
  }
  return { status: "failed", output: ["timed out waiting for the operation"] };
}
