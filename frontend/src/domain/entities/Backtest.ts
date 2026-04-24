// Backtest domain entity types

export type StrategyType = "sma_crossover" | "rsi";

export interface SMAParams {
  fast: number;
  slow: number;
}

export interface RSIParams {
  period: number;
  overbought: number;
  oversold: number;
}

export type StrategyParams = SMAParams | RSIParams | Record<string, number>;

export interface BacktestSubmitRequest {
  symbol: string;
  strategy: StrategyType;
  params: StrategyParams;
  start_date: string; // ISO date string "YYYY-MM-DD"
  end_date: string;   // ISO date string "YYYY-MM-DD"
}

export interface EquityPoint {
  date: string;
  equity: number;
}

export interface BacktestResult {
  symbol: string;
  strategy: StrategyType;
  start_date: string;
  end_date: string;
  return_pct: number;
  max_drawdown_pct: number;
  win_rate_pct: number;
  num_trades: number;
  equity_curve: EquityPoint[];
  params: StrategyParams;
}

export type BacktestStatus = "pending" | "running" | "completed" | "failed";

export interface BacktestStatusResponse {
  task_id: string;
  status: BacktestStatus;
  result?: BacktestResult;
  error?: string;
}

export interface BacktestSubmitResponse {
  task_id: string;
  status: string;
  message: string;
}

export const DEFAULT_SMA_PARAMS: SMAParams = { fast: 10, slow: 50 };
export const DEFAULT_RSI_PARAMS: RSIParams = {
  period: 14,
  overbought: 70,
  oversold: 30,
};
