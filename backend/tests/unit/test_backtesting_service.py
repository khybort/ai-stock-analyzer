"""Tests for BacktestingService"""
from datetime import date
from unittest.mock import MagicMock, patch

import numpy as np
import pandas as pd
import pytest

from src.domain.entities.backtest import BacktestRequest, BacktestResult, StrategyType
from src.infrastructure.external.backtesting_service import BacktestingService

# ---- helpers ----------------------------------------------------------------


def _make_ohlcv_dicts(n: int = 200) -> list:
    """Return a list of n OHLCV dicts as returned by YahooFinanceClient."""
    from datetime import timedelta

    base = date(2023, 1, 2)
    rows = []
    price = 150.0
    rng = np.random.default_rng(42)
    for i in range(n):
        change = rng.normal(0, 1.5)
        open_ = price
        close = max(1.0, price + change)
        high = max(open_, close) + abs(rng.normal(0, 0.5))
        low = min(open_, close) - abs(rng.normal(0, 0.5))
        rows.append(
            {
                "timestamp": (base + timedelta(days=i)).isoformat(),
                "open": round(open_, 2),
                "high": round(high, 2),
                "low": round(low, 2),
                "close": round(close, 2),
                "volume": int(rng.integers(1_000_000, 5_000_000)),
            }
        )
        price = close
    return rows


# ---- unit tests -------------------------------------------------------------


def test_to_dataframe_columns():
    svc = BacktestingService()
    rows = _make_ohlcv_dicts(100)
    df = svc._to_dataframe(rows)
    assert list(df.columns) == ["Open", "High", "Low", "Close", "Volume"]
    assert isinstance(df.index, pd.DatetimeIndex)


def test_to_dataframe_sorted():
    svc = BacktestingService()
    rows = _make_ohlcv_dicts(100)
    df = svc._to_dataframe(rows)
    assert df.index.is_monotonic_increasing


def test_sample_equity_curve_max_100():
    svc = BacktestingService()
    # 300 fake equity points
    curve = pd.DataFrame(
        {"Equity": np.linspace(10000, 15000, 300)}, index=pd.date_range("2023-01-01", periods=300)
    )
    sampled = svc._sample_equity_curve(curve)
    assert len(sampled) <= 100
    for point in sampled:
        assert "date" in point
        assert "equity" in point


def test_run_sma_crossover_returns_result():
    svc = BacktestingService()
    rows = _make_ohlcv_dicts(200)
    req = BacktestRequest(
        symbol="TEST",
        strategy=StrategyType.SMA_CROSSOVER,
        start_date=date(2023, 1, 2),
        end_date=date(2023, 7, 19),
        params={"fast": 5, "slow": 20},
    )
    result = svc.run(req, rows)
    assert isinstance(result, BacktestResult)
    assert result.symbol == "TEST"
    assert isinstance(result.return_pct, float)
    assert isinstance(result.max_drawdown_pct, float)
    assert isinstance(result.num_trades, int)
    assert len(result.equity_curve) <= 100


def test_run_rsi_returns_result():
    svc = BacktestingService()
    rows = _make_ohlcv_dicts(200)
    req = BacktestRequest(
        symbol="TEST",
        strategy=StrategyType.RSI,
        start_date=date(2023, 1, 2),
        end_date=date(2023, 7, 19),
    )
    result = svc.run(req, rows)
    assert isinstance(result, BacktestResult)
    assert result.strategy == StrategyType.RSI


def test_run_raises_on_insufficient_data():
    svc = BacktestingService()
    rows = _make_ohlcv_dicts(5)  # far too few candles
    req = BacktestRequest(
        symbol="TEST",
        strategy=StrategyType.SMA_CROSSOVER,
        start_date=date(2023, 1, 2),
        end_date=date(2023, 1, 7),
    )
    with pytest.raises(ValueError, match="insufficient data"):
        svc.run(req, rows)
