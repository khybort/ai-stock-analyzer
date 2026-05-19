import { useEffect, useRef, useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import MainLayout from '@/presentation/layouts/MainLayout';
import BacktestForm from '@/presentation/components/backtest/BacktestForm';
import BacktestResults from '@/presentation/components/backtest/BacktestResults';
import type { BacktestSubmitRequest, BacktestResult, BacktestStatus } from '@/domain/entities/Backtest';
import { submitBacktest, pollBacktest } from '@/infrastructure/repositories/BacktestRepository';
import { Alert, Card, PageHeader, Spinner } from '@/design-system';

const POLL_INTERVAL_MS = 2000;
const MAX_POLLS = 150;

export default function BacktestPage() {
  const [taskId, setTaskId] = useState<string | null>(null);
  const [pollStatus, setPollStatus] = useState<BacktestStatus>('pending');
  const [result, setResult] = useState<BacktestResult | null>(null);
  const [pollError, setPollError] = useState<string | null>(null);
  const pollCount = useRef(0);
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const submitMutation = useMutation({
    mutationFn: (req: BacktestSubmitRequest) => submitBacktest(req),
    onSuccess: (data) => {
      setTaskId(data.task_id);
      setPollStatus('pending');
      setResult(null);
      setPollError(null);
      pollCount.current = 0;
    },
    onError: (err: Error) => setPollError(err.message),
  });

  useEffect(() => {
    if (!taskId) return;
    const clearPolling = () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
    };

    intervalRef.current = setInterval(async () => {
      pollCount.current += 1;
      if (pollCount.current > MAX_POLLS) {
        clearPolling();
        setPollError('Backtest timed out. Please try again.');
        return;
      }
      try {
        const response = await pollBacktest(taskId);
        setPollStatus(response.status);
        if (response.status === 'completed' && response.result) {
          setResult(response.result);
          clearPolling();
        } else if (response.status === 'failed') {
          setPollError(response.error ?? 'Backtest failed');
          clearPolling();
        }
      } catch (err) {
        setPollError(err instanceof Error ? err.message : 'Polling error');
        clearPolling();
      }
    }, POLL_INTERVAL_MS);
    return clearPolling;
  }, [taskId]);

  const isLoading =
    submitMutation.isPending || (!!taskId && (pollStatus === 'pending' || pollStatus === 'running'));

  function handleSubmit(req: BacktestSubmitRequest) {
    submitMutation.mutate(req);
  }

  return (
    <MainLayout>
      <PageHeader
        eyebrow="Lab"
        title="Strategy Backtester"
        subtitle="Run historical strategy simulations against real market data — SMA crossovers, RSI signals, and more."
      />

      <div className="mt-md flex flex-col gap-md">
        <Card variant="glass">
          <BacktestForm onSubmit={handleSubmit} isLoading={isLoading} />
        </Card>

        {isLoading && !result ? (
          <Card variant="solid" className="flex items-center gap-3">
            <Spinner />
            <span className="text-body-md text-on-surface-variant">
              {pollStatus === 'pending' ? 'Queuing backtest…' : 'Running backtest…'}
            </span>
          </Card>
        ) : null}

        {pollError ? <Alert tone="danger" title="Backtest failed">{pollError}</Alert> : null}

        {result ? (
          <Card variant="glass">
            <BacktestResults result={result} />
          </Card>
        ) : null}
      </div>
    </MainLayout>
  );
}
