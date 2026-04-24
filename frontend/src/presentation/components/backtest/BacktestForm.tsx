import React, { useState } from "react";
import type {
  BacktestSubmitRequest,
  StrategyType,
  SMAParams,
  RSIParams,
} from "@/domain/entities/Backtest";
import { DEFAULT_SMA_PARAMS, DEFAULT_RSI_PARAMS } from "@/domain/entities/Backtest";

interface Props {
  onSubmit: (req: BacktestSubmitRequest) => void;
  isLoading: boolean;
}

export default function BacktestForm({ onSubmit, isLoading }: Props) {
  const [symbol, setSymbol] = useState("AAPL");
  const [strategy, setStrategy] = useState<StrategyType>("sma_crossover");
  const [startDate, setStartDate] = useState("2022-01-01");
  const [endDate, setEndDate] = useState("2023-12-31");
  const [smaParams, setSmaParams] = useState<SMAParams>({ ...DEFAULT_SMA_PARAMS });
  const [rsiParams, setRsiParams] = useState<RSIParams>({ ...DEFAULT_RSI_PARAMS });

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const params = strategy === "sma_crossover" ? smaParams : rsiParams;
    onSubmit({
      symbol: symbol.toUpperCase().trim(),
      strategy,
      params,
      start_date: startDate,
      end_date: endDate,
    });
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="bg-gray-800 rounded-xl p-6 space-y-5 border border-gray-700"
    >
      <h2 className="text-xl font-semibold text-white">Run Backtest</h2>

      {/* Symbol */}
      <div>
        <label className="block text-sm text-gray-400 mb-1">Symbol</label>
        <input
          type="text"
          value={symbol}
          onChange={(e) => setSymbol(e.target.value.toUpperCase())}
          placeholder="e.g. AAPL"
          required
          maxLength={10}
          className="w-full bg-gray-700 text-white rounded-lg px-3 py-2 border border-gray-600 focus:outline-none focus:border-blue-500"
        />
      </div>

      {/* Strategy */}
      <div>
        <label className="block text-sm text-gray-400 mb-1">Strategy</label>
        <select
          value={strategy}
          onChange={(e) => setStrategy(e.target.value as StrategyType)}
          className="w-full bg-gray-700 text-white rounded-lg px-3 py-2 border border-gray-600 focus:outline-none focus:border-blue-500"
        >
          <option value="sma_crossover">SMA Crossover</option>
          <option value="rsi">RSI Overbought / Oversold</option>
        </select>
      </div>

      {/* Strategy params */}
      {strategy === "sma_crossover" ? (
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm text-gray-400 mb-1">Fast SMA</label>
            <input
              type="number"
              min={2}
              max={200}
              value={smaParams.fast}
              onChange={(e) =>
                setSmaParams((p) => ({ ...p, fast: Number(e.target.value) }))
              }
              className="w-full bg-gray-700 text-white rounded-lg px-3 py-2 border border-gray-600 focus:outline-none focus:border-blue-500"
            />
          </div>
          <div>
            <label className="block text-sm text-gray-400 mb-1">Slow SMA</label>
            <input
              type="number"
              min={2}
              max={500}
              value={smaParams.slow}
              onChange={(e) =>
                setSmaParams((p) => ({ ...p, slow: Number(e.target.value) }))
              }
              className="w-full bg-gray-700 text-white rounded-lg px-3 py-2 border border-gray-600 focus:outline-none focus:border-blue-500"
            />
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-3 gap-4">
          <div>
            <label className="block text-sm text-gray-400 mb-1">RSI Period</label>
            <input
              type="number"
              min={2}
              max={50}
              value={rsiParams.period}
              onChange={(e) =>
                setRsiParams((p) => ({ ...p, period: Number(e.target.value) }))
              }
              className="w-full bg-gray-700 text-white rounded-lg px-3 py-2 border border-gray-600 focus:outline-none focus:border-blue-500"
            />
          </div>
          <div>
            <label className="block text-sm text-gray-400 mb-1">Overbought</label>
            <input
              type="number"
              min={50}
              max={99}
              value={rsiParams.overbought}
              onChange={(e) =>
                setRsiParams((p) => ({ ...p, overbought: Number(e.target.value) }))
              }
              className="w-full bg-gray-700 text-white rounded-lg px-3 py-2 border border-gray-600 focus:outline-none focus:border-blue-500"
            />
          </div>
          <div>
            <label className="block text-sm text-gray-400 mb-1">Oversold</label>
            <input
              type="number"
              min={1}
              max={49}
              value={rsiParams.oversold}
              onChange={(e) =>
                setRsiParams((p) => ({ ...p, oversold: Number(e.target.value) }))
              }
              className="w-full bg-gray-700 text-white rounded-lg px-3 py-2 border border-gray-600 focus:outline-none focus:border-blue-500"
            />
          </div>
        </div>
      )}

      {/* Date range */}
      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm text-gray-400 mb-1">Start Date</label>
          <input
            type="date"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
            required
            className="w-full bg-gray-700 text-white rounded-lg px-3 py-2 border border-gray-600 focus:outline-none focus:border-blue-500"
          />
        </div>
        <div>
          <label className="block text-sm text-gray-400 mb-1">End Date</label>
          <input
            type="date"
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
            required
            className="w-full bg-gray-700 text-white rounded-lg px-3 py-2 border border-gray-600 focus:outline-none focus:border-blue-500"
          />
        </div>
      </div>

      <button
        type="submit"
        disabled={isLoading}
        className="w-full py-2.5 rounded-lg bg-blue-600 hover:bg-blue-500 disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold transition-colors"
      >
        {isLoading ? "Running backtest..." : "Run Backtest"}
      </button>
    </form>
  );
}
