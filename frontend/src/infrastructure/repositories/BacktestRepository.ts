import type {
  BacktestSubmitRequest,
  BacktestSubmitResponse,
  BacktestStatusResponse,
} from "@/domain/entities/Backtest";

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

/**
 * Submit a backtest to the backend.
 * Returns a task_id that can be polled via pollBacktest().
 */
export async function submitBacktest(
  request: BacktestSubmitRequest
): Promise<BacktestSubmitResponse> {
  const token = localStorage.getItem("access_token");
  const res = await fetch(`${API_BASE}/api/v1/backtest`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify(request),
  });

  if (!res.ok) {
    const detail = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(detail.detail ?? "Failed to submit backtest");
  }

  return res.json() as Promise<BacktestSubmitResponse>;
}

/**
 * Poll the status of a running or completed backtest.
 */
export async function pollBacktest(
  taskId: string
): Promise<BacktestStatusResponse> {
  const token = localStorage.getItem("access_token");
  const res = await fetch(`${API_BASE}/api/v1/backtest/${taskId}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });

  if (!res.ok) {
    const detail = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(detail.detail ?? "Failed to poll backtest status");
  }

  return res.json() as Promise<BacktestStatusResponse>;
}
