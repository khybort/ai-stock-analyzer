import React from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import type { BacktestResult } from "@/domain/entities/Backtest";

interface Props {
  result: BacktestResult;
}

function StatCard({
  label,
  value,
  color,
}: {
  label: string;
  value: string;
  color?: string;
}) {
  return (
    <div className="bg-gray-700 rounded-lg p-4 flex flex-col gap-1">
      <span className="text-xs text-gray-400 uppercase tracking-wide">{label}</span>
      <span className={`text-2xl font-bold ${color ?? "text-white"}`}>{value}</span>
    </div>
  );
}

export default function BacktestResults({ result }: Props) {
  const returnColor =
    result.return_pct >= 0 ? "text-green-400" : "text-red-400";
  const drawdownColor = "text-red-400";

  const strategyLabel =
    result.strategy === "sma_crossover" ? "SMA Crossover" : "RSI Overbought/Oversold";

  const paramsLabel =
    result.strategy === "sma_crossover"
      ? `Fast ${(result.params as { fast: number }).fast} / Slow ${(result.params as { slow: number }).slow}`
      : `Period ${(result.params as { period: number }).period} | OB ${(result.params as { overbought: number }).overbought} / OS ${(result.params as { oversold: number }).oversold}`;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-lg font-semibold text-white">
            {result.symbol} — {strategyLabel}
          </h3>
          <p className="text-sm text-gray-400">
            {result.start_date} to {result.end_date} &bull; {paramsLabel}
          </p>
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <StatCard
          label="Total Return"
          value={`${result.return_pct >= 0 ? "+" : ""}${result.return_pct.toFixed(2)}%`}
          color={returnColor}
        />
        <StatCard
          label="Max Drawdown"
          value={`${result.max_drawdown_pct.toFixed(2)}%`}
          color={drawdownColor}
        />
        <StatCard
          label="Win Rate"
          value={
            result.num_trades > 0
              ? `${result.win_rate_pct.toFixed(1)}%`
              : "N/A"
          }
        />
        <StatCard label="Trades" value={String(result.num_trades)} />
      </div>

      {/* Equity Curve */}
      <div className="bg-gray-700 rounded-xl p-4">
        <h4 className="text-sm font-medium text-gray-300 mb-4">Equity Curve</h4>
        {result.equity_curve.length > 1 ? (
          <ResponsiveContainer width="100%" height={280}>
            <LineChart
              data={result.equity_curve}
              margin={{ top: 4, right: 16, left: 0, bottom: 0 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis
                dataKey="date"
                tick={{ fontSize: 11, fill: "#9CA3AF" }}
                tickFormatter={(v: string) => v.slice(0, 7)}
                interval="preserveStartEnd"
              />
              <YAxis
                tick={{ fontSize: 11, fill: "#9CA3AF" }}
                tickFormatter={(v: number) => `$${v.toLocaleString()}`}
                width={72}
              />
              <Tooltip
                contentStyle={{
                  backgroundColor: "#1F2937",
                  border: "1px solid #374151",
                  borderRadius: "0.5rem",
                }}
                labelStyle={{ color: "#D1D5DB" }}
                formatter={(v: number) => [`$${v.toLocaleString()}`, "Equity"]}
              />
              <Line
                type="monotone"
                dataKey="equity"
                stroke="#3B82F6"
                dot={false}
                strokeWidth={2}
              />
            </LineChart>
          </ResponsiveContainer>
        ) : (
          <p className="text-gray-400 text-sm">
            Not enough data points to render equity curve.
          </p>
        )}
      </div>
    </div>
  );
}
