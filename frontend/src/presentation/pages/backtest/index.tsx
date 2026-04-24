import React, { useEffect, useRef, useState } from "react";
import { useMutation } from "@tanstack/react-query";
import BacktestForm from "@/presentation/components/backtest/BacktestForm";
import BacktestResults from "@/presentation/components/backtest/BacktestResults";
import type {
  BacktestSubmitRequest,
  BacktestResult,
  BacktestStatus,
} from "@/domain/entities/Backtest";
import {
  submitBacktest,
  pollBacktest,
} from "@/infrastructure/repositories/BacktestRepository";

const POLL_INTERVAL_MS = 2000;
const MAX_POLLS = 150; // ~5 minutes

export default function BacktestPage() {
  const [taskId, setTaskId] = useState<string | null>(null);
  const [pollStatus, setPollStatus] = useState<BacktestStatus>("pending");
  const [result, setResult] = useState<BacktestResult | null>(null);
  const [pollError, setPollError] = useState<string | null>(null);
  const pollCount = useRef(0);
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

  // Submit mutation
  const submitMutation = useMutation({
    mutationFn: (req: BacktestSubmitRequest) => submitBacktest(req),
    onSuccess: (data) => {
      setTaskId(data.task_id);
      setPollStatus("pending");
      setResult(null);
      setPollError(null);
      pollCount.current = 0;
    },
    onError: (err: Error) => {
      setPollError(err.message);
    },
  });

  // Polling effect
  useEffect(() => {
    if (!taskId) return;

    function clearPolling() {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
    }

    intervalRef.current = setInterval(async () => {
      pollCount.current += 1;
      if (pollCount.current > MAX_POLLS) {
        clearPolling();
        setPollError("Backtest timed out. Please try again.");
        return;
      }

      try {
        const response = await pollBacktest(taskId);
        setPollStatus(response.status);

        if (response.status === "completed" && response.result) {
          setResult(response.result);
          clearPolling();
        } else if (response.status === "failed") {
          setPollError(response.error ?? "Backtest failed");
          clearPolling();
        }
      } catch (err) {
        setPollError(err instanceof Error ? err.message : "Polling error");
        clearPolling();
      }
    }, POLL_INTERVAL_MS);

    return clearPolling;
  }, [taskId]);

  const isLoading =
    submitMutation.isPending ||
    (!!taskId && (pollStatus === "pending" || pollStatus === "running"));

  function handleSubmit(req: BacktestSubmitRequest) {
    submitMutation.mutate(req);
  }

  return (
    <div className="min-h-screen bg-gray-900 text-white px-4 py-8">
      <div className="max-w-4xl mx-auto space-y-8">
        {/* Page header */}
        <div>
          <h1 className="text-3xl font-bold text-white">Strategy Backtester</h1>
          <p className="text-gray-400 mt-1">
            Test trading strategies on historical data.
          </p>
        </div>

        {/* Form */}
        <BacktestForm onSubmit={handleSubmit} isLoading={isLoading} />

        {/* Loading state */}
        {isLoading && !result && (
          <div className="bg-gray-800 rounded-xl p-6 border border-gray-700 flex items-center gap-3">
            <div className="w-5 h-5 border-2 border-blue-500 border-t-transparent rounded-full animate-spin" />
            <span className="text-gray-300">
              {pollStatus === "pending" ? "Queuing backtest..." : "Running backtest..."}
            </span>
          </div>
        )}

        {/* Error state */}
        {pollError && (
          <div className="bg-red-900/30 border border-red-700 rounded-xl p-4 text-red-300">
            {pollError}
          </div>
        )}

        {/* Results */}
        {result && (
          <div className="bg-gray-800 rounded-xl p-6 border border-gray-700">
            <BacktestResults result={result} />
          </div>
        )}
      </div>
    </div>
  );
}
