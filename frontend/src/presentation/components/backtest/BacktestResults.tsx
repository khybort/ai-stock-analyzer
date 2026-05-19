import { LineChart, Line, ResponsiveContainer } from 'recharts';
import type { BacktestResult } from '@/domain/entities/Backtest';
import { MetricCard, StatGrid } from '@/design-system/composites';
import { Card } from '@/design-system/primitives/Card';
import {
  ThemedCartesianGrid,
  ThemedTooltip,
  ThemedXAxis,
  ThemedYAxis,
  useChartTokens,
} from '@/design-system/charts';
import { EmptyState } from '@/design-system/primitives/EmptyState';

interface Props {
  result: BacktestResult;
}

export default function BacktestResults({ result }: Props) {
  const tokens = useChartTokens();

  const strategyLabel =
    result.strategy === 'sma_crossover' ? 'SMA Crossover' : 'RSI Overbought/Oversold';

  const paramsLabel =
    result.strategy === 'sma_crossover'
      ? `Fast ${(result.params as { fast: number }).fast} / Slow ${(result.params as { slow: number }).slow}`
      : `Period ${(result.params as { period: number }).period} | OB ${(result.params as { overbought: number }).overbought} / OS ${(result.params as { oversold: number }).oversold}`;

  return (
    <div className="space-y-md">
      <header className="flex items-center justify-between">
        <div>
          <h3 className="text-headline-sm text-on-surface">
            <span className="num">{result.symbol}</span> — {strategyLabel}
          </h3>
          <p className="text-body-sm text-on-surface-variant">
            {result.start_date} to {result.end_date} · {paramsLabel}
          </p>
        </div>
      </header>

      <StatGrid columns={4}>
        <MetricCard
          label="Total Return"
          value={`${result.return_pct >= 0 ? '+' : ''}${result.return_pct.toFixed(2)}%`}
          accent={result.return_pct >= 0 ? 'success' : 'danger'}
        />
        <MetricCard
          label="Max Drawdown"
          value={`${result.max_drawdown_pct.toFixed(2)}%`}
          accent="danger"
        />
        <MetricCard
          label="Win Rate"
          value={result.num_trades > 0 ? `${result.win_rate_pct.toFixed(1)}%` : 'N/A'}
        />
        <MetricCard label="Trades" value={String(result.num_trades)} />
      </StatGrid>

      <Card variant="glass" padded={false} className="p-md">
        <h4 className="text-label-caps text-on-surface-variant uppercase mb-md">Equity Curve</h4>
        {result.equity_curve.length > 1 ? (
          <ResponsiveContainer width="100%" height={300}>
            <LineChart
              data={result.equity_curve}
              margin={{ top: 4, right: 16, left: 0, bottom: 0 }}
            >
              <ThemedCartesianGrid tokens={tokens} />
              <ThemedXAxis
                tokens={tokens}
                dataKey="date"
                tickFormatter={(v: string) => v.slice(0, 7)}
                interval="preserveStartEnd"
              />
              <ThemedYAxis
                tokens={tokens}
                tickFormatter={(v: number) => `$${v.toLocaleString()}`}
                width={72}
              />
              <ThemedTooltip
                tokens={tokens}
                formatter={(v: number) => [`$${v.toLocaleString()}`, 'Equity']}
              />
              <Line
                type="monotone"
                dataKey="equity"
                stroke={tokens.primary}
                dot={false}
                strokeWidth={2}
              />
            </LineChart>
          </ResponsiveContainer>
        ) : (
          <EmptyState
            icon="show_chart"
            title="Not enough data"
            description="The backtest didn't produce enough data points to render an equity curve."
          />
        )}
      </Card>
    </div>
  );
}
