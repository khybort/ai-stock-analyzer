"""BacktestingService — wraps backtesting.py with SMA Crossover and RSI strategies.

Key conventions from backtesting.py:
  - DataFrame must have columns: Open, High, Low, Close, Volume (capitalised)
  - Index must be a DatetimeIndex
  - Strategy subclasses implement init() and next()
  - bt = Backtest(data, Strategy, cash=10000, commission=0.002)
  - stats = bt.run()   →  pandas Series
    stats['Return [%]'], stats['Max. Drawdown [%]'], stats['Win Rate [%]'],
    stats['# Trades'], stats['_equity_curve']  (DataFrame with 'Equity' column)
"""
from __future__ import annotations

import logging
from datetime import date
from typing import Any, Dict, List

import numpy as np
import pandas as pd
from backtesting import Backtest, Strategy
from backtesting.lib import crossover

from src.domain.entities.backtest import BacktestRequest, BacktestResult, StrategyType

logger = logging.getLogger(__name__)

# Minimum candles required to produce a meaningful backtest
_MIN_ROWS = 60


# ---------------------------------------------------------------------------
# Strategy definitions
# ---------------------------------------------------------------------------


class _SMAcrossover(Strategy):
    fast: int = 10
    slow: int = 50

    def init(self) -> None:
        close = self.data.Close
        self.sma_fast = self.I(lambda c, n: pd.Series(c).rolling(n).mean().values, close, self.fast)
        self.sma_slow = self.I(lambda c, n: pd.Series(c).rolling(n).mean().values, close, self.slow)

    def next(self) -> None:
        if crossover(self.sma_fast, self.sma_slow):
            self.buy()
        elif crossover(self.sma_slow, self.sma_fast):
            self.sell()


class _RSI(Strategy):
    period: int = 14
    overbought: int = 70
    oversold: int = 30

    def init(self) -> None:
        close = pd.Series(self.data.Close)

        def _rsi(prices: np.ndarray, n: int) -> np.ndarray:
            s = pd.Series(prices)
            delta = s.diff()
            gain = delta.clip(lower=0).rolling(n).mean()
            loss = (-delta.clip(upper=0)).rolling(n).mean()
            rs = gain / loss.replace(0, np.nan)
            rsi = 100 - (100 / (1 + rs))
            return rsi.fillna(50).values

        self.rsi = self.I(_rsi, self.data.Close, self.period)

    def next(self) -> None:
        if self.rsi[-1] < self.oversold and not self.position:
            self.buy()
        elif self.rsi[-1] > self.overbought and self.position:
            self.sell()


# ---------------------------------------------------------------------------
# Service
# ---------------------------------------------------------------------------


class BacktestingService:
    """Runs backtests using the backtesting.py library."""

    def run(self, request: BacktestRequest, ohlcv_rows: List[Dict[str, Any]]) -> BacktestResult:
        """
        Run a backtest.

        Parameters
        ----------
        request:
            Validated BacktestRequest domain entity.
        ohlcv_rows:
            Raw OHLCV data from YahooFinanceClient.get_historical_data().
            Each dict has keys: timestamp, open, high, low, close, volume.

        Returns
        -------
        BacktestResult domain entity.

        Raises
        ------
        ValueError
            If there are insufficient data rows to run the strategy.
        """
        df = self._to_dataframe(ohlcv_rows)

        if len(df) < _MIN_ROWS:
            raise ValueError(f"insufficient data: need at least {_MIN_ROWS} candles, got {len(df)}")

        strategy_cls, strategy_params = self._resolve_strategy(request)

        # backtesting.py uses class-level attributes for strategy parameters
        # We subclass dynamically to inject the user-supplied params safely
        strategy_with_params = type(
            f"_{strategy_cls.__name__}_configured",
            (strategy_cls,),
            dict(strategy_params),
        )

        bt = Backtest(df, strategy_with_params, cash=10_000, commission=0.002)
        stats = bt.run()

        return_pct = float(stats.get("Return [%]", 0.0) or 0.0)
        max_drawdown_pct = float(stats.get("Max. Drawdown [%]", 0.0) or 0.0)
        win_rate_raw = stats.get("Win Rate [%]", None)
        win_rate_pct = (
            float(win_rate_raw)
            if win_rate_raw is not None
            and not (isinstance(win_rate_raw, float) and np.isnan(win_rate_raw))
            else 0.0
        )
        num_trades = int(stats.get("# Trades", 0) or 0)

        equity_curve_df: pd.DataFrame = stats["_equity_curve"]
        equity_curve = self._sample_equity_curve(equity_curve_df)

        return BacktestResult(
            symbol=request.symbol,
            strategy=request.strategy,
            start_date=request.start_date,
            end_date=request.end_date,
            return_pct=round(return_pct, 4),
            max_drawdown_pct=round(max_drawdown_pct, 4),
            win_rate_pct=round(win_rate_pct, 2),
            num_trades=num_trades,
            equity_curve=equity_curve,
            params=request.params,
        )

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _to_dataframe(self, rows: List[Dict[str, Any]]) -> pd.DataFrame:
        """Convert Yahoo OHLCV dicts to a backtesting.py-compatible DataFrame."""
        df = pd.DataFrame(rows)
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df = df.sort_values("timestamp").set_index("timestamp")
        df.index.name = None
        df = df.rename(
            columns={
                "open": "Open",
                "high": "High",
                "low": "Low",
                "close": "Close",
                "volume": "Volume",
            }
        )
        # Keep only the required columns in the required order
        df = df[["Open", "High", "Low", "Close", "Volume"]]
        df = df.astype(
            {
                "Open": float,
                "High": float,
                "Low": float,
                "Close": float,
                "Volume": float,
            }
        )
        return df

    def _sample_equity_curve(
        self, equity_df: pd.DataFrame, max_points: int = 100
    ) -> List[Dict[str, Any]]:
        """Down-sample the equity curve to at most max_points data points."""
        n = len(equity_df)
        if n == 0:
            return []
        step = max(1, n // max_points)
        sampled = equity_df.iloc[::step]
        return [
            {
                "date": idx.strftime("%Y-%m-%d") if hasattr(idx, "strftime") else str(idx),
                "equity": round(float(row["Equity"]), 2),
            }
            for idx, row in sampled.iterrows()
        ]

    def _resolve_strategy(self, request: BacktestRequest):
        """Return (strategy_class, params_dict) for the requested strategy."""
        if request.strategy == StrategyType.SMA_CROSSOVER:
            return _SMAcrossover, {
                "fast": int(request.params.get("fast", 10)),
                "slow": int(request.params.get("slow", 50)),
            }
        if request.strategy == StrategyType.RSI:
            return _RSI, {
                "period": int(request.params.get("period", 14)),
                "overbought": int(request.params.get("overbought", 70)),
                "oversold": int(request.params.get("oversold", 30)),
            }
        raise ValueError(f"Unknown strategy: {request.strategy}")
