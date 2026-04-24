# Phase 5: Backtesting Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a fully async backtesting engine to the AI stock analyzer — fetch historical OHLCV data from Yahoo Finance, run SMA Crossover and RSI strategies via the `backtesting.py` library in a Celery worker, expose `POST /api/v1/backtest` + `GET /api/v1/backtest/{task_id}` endpoints, and render a form with equity-curve chart on a new `/backtest` frontend page.

**Architecture:** A `BacktestRequest` / `BacktestResult` domain entity pair lives in the domain layer. A `BacktestingService` in the infrastructure layer wraps `backtesting.py`, converts Yahoo OHLCV dicts to a capitalized-column pandas DataFrame, and implements both strategies as `backtesting.Strategy` subclasses. A `RunBacktestUseCase` in the application layer orchestrates fetching + running. A `run_backtest_task` Celery task stores nothing in the DB — the Celery result backend (Redis) is the store. The GET endpoint queries `AsyncResult(task_id)` and maps the state to a status+result envelope. The frontend follows the existing React Query mutation + polling pattern already used for analysis.

**Tech Stack:** Python `backtesting` library, pandas 2.1.3, numpy 1.26.2, FastAPI, Celery 5.3.4 / Redis, React Query, TypeScript, Tailwind CSS, Recharts (already present in project).

---

## File Map

### New Backend Files
| File | Responsibility |
|------|---------------|
| `backend/src/domain/entities/backtest.py` | `BacktestRequest`, `BacktestResult` dataclasses |
| `backend/src/infrastructure/external/backtesting_service.py` | Wraps `backtesting.py`, SMA + RSI strategies |
| `backend/src/application/use_cases/run_backtest_use_case.py` | Fetch → run → return result |
| `backend/src/presentation/api/backtest.py` | POST /backtest + GET /backtest/{task_id} |
| `backend/tests/unit/test_backtest_entity.py` | Domain entity tests |
| `backend/tests/unit/test_backtesting_service.py` | Service tests |
| `backend/tests/unit/test_run_backtest_use_case.py` | Use case tests |

### Modified Backend Files
| File | Change |
|------|--------|
| `backend/src/presentation/api/__init__.py` | Register backtest router |
| `backend/src/infrastructure/scheduler/tasks.py` | Add `run_backtest_task` Celery task |

### New Frontend Files
| File | Responsibility |
|------|---------------|
| `frontend/src/domain/entities/Backtest.ts` | TypeScript request/result types |
| `frontend/src/infrastructure/repositories/BacktestRepository.ts` | `runBacktest()` + `pollBacktest()` |
| `frontend/src/presentation/components/backtest/BacktestForm.tsx` | Symbol / strategy / date range form |
| `frontend/src/presentation/components/backtest/BacktestResults.tsx` | Stats cards + equity curve chart |
| `frontend/src/presentation/pages/backtest/index.tsx` | `/backtest` page — form + results |

---

## Task 1: BacktestRequest + BacktestResult domain entities

**Files:**
- Create: `backend/src/domain/entities/backtest.py`
- Create: `backend/tests/unit/test_backtest_entity.py`

- [ ] **Step 1.1: Write the failing test**

Create `backend/tests/unit/test_backtest_entity.py`:

```python
"""Tests for backtest domain entities"""
from datetime import date
from src.domain.entities.backtest import BacktestRequest, BacktestResult, StrategyType


def test_backtest_request_defaults():
    req = BacktestRequest(
        symbol="AAPL",
        strategy=StrategyType.SMA_CROSSOVER,
        start_date=date(2023, 1, 1),
        end_date=date(2023, 12, 31),
    )
    assert req.symbol == "AAPL"
    assert req.strategy == StrategyType.SMA_CROSSOVER
    # Default SMA params
    assert req.params["fast"] == 10
    assert req.params["slow"] == 50


def test_backtest_request_rsi_defaults():
    req = BacktestRequest(
        symbol="TSLA",
        strategy=StrategyType.RSI,
        start_date=date(2023, 1, 1),
        end_date=date(2023, 12, 31),
    )
    assert req.params["period"] == 14
    assert req.params["overbought"] == 70
    assert req.params["oversold"] == 30


def test_backtest_request_custom_params():
    req = BacktestRequest(
        symbol="MSFT",
        strategy=StrategyType.SMA_CROSSOVER,
        start_date=date(2022, 1, 1),
        end_date=date(2022, 12, 31),
        params={"fast": 5, "slow": 20},
    )
    assert req.params["fast"] == 5
    assert req.params["slow"] == 20


def test_backtest_result_fields():
    result = BacktestResult(
        symbol="AAPL",
        strategy=StrategyType.SMA_CROSSOVER,
        start_date=date(2023, 1, 1),
        end_date=date(2023, 12, 31),
        return_pct=15.3,
        max_drawdown_pct=-8.2,
        win_rate_pct=55.0,
        num_trades=12,
        equity_curve=[{"date": "2023-01-01", "equity": 10000.0}],
        params={"fast": 10, "slow": 50},
    )
    assert result.return_pct == 15.3
    assert result.max_drawdown_pct == -8.2
    assert result.win_rate_pct == 55.0
    assert result.num_trades == 12
    assert len(result.equity_curve) == 1


def test_backtest_result_to_dict():
    result = BacktestResult(
        symbol="AAPL",
        strategy=StrategyType.SMA_CROSSOVER,
        start_date=date(2023, 1, 1),
        end_date=date(2023, 12, 31),
        return_pct=15.3,
        max_drawdown_pct=-8.2,
        win_rate_pct=55.0,
        num_trades=12,
        equity_curve=[{"date": "2023-01-01", "equity": 10000.0}],
        params={"fast": 10, "slow": 50},
    )
    d = result.to_dict()
    assert d["symbol"] == "AAPL"
    assert d["strategy"] == "sma_crossover"
    assert d["return_pct"] == 15.3
    assert d["start_date"] == "2023-01-01"
    assert d["end_date"] == "2023-12-31"
    assert isinstance(d["equity_curve"], list)
```

- [ ] **Step 1.2: Run test to confirm failure**

```bash
cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-backtest/backend
python3 -m pytest tests/unit/test_backtest_entity.py -v
```

Expected: `ModuleNotFoundError: No module named 'src.domain.entities.backtest'`

- [ ] **Step 1.3: Implement the entity**

Create `backend/src/domain/entities/backtest.py`:

```python
"""Backtest domain entities"""
from dataclasses import dataclass, field
from datetime import date
from enum import Enum
from typing import Any, Dict, List


class StrategyType(str, Enum):
    """Supported backtesting strategies"""
    SMA_CROSSOVER = "sma_crossover"
    RSI = "rsi"


_DEFAULT_PARAMS: Dict[StrategyType, Dict[str, Any]] = {
    StrategyType.SMA_CROSSOVER: {"fast": 10, "slow": 50},
    StrategyType.RSI: {"period": 14, "overbought": 70, "oversold": 30},
}


@dataclass
class BacktestRequest:
    """Request to run a backtest"""
    symbol: str
    strategy: StrategyType
    start_date: date
    end_date: date
    params: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        # Normalise symbol
        self.symbol = self.symbol.upper().strip()
        # Merge caller-supplied params over defaults so callers can override selectively
        defaults = dict(_DEFAULT_PARAMS.get(self.strategy, {}))
        defaults.update(self.params)
        self.params = defaults


@dataclass
class BacktestResult:
    """Result of a completed backtest"""
    symbol: str
    strategy: StrategyType
    start_date: date
    end_date: date
    return_pct: float
    max_drawdown_pct: float
    win_rate_pct: float
    num_trades: int
    equity_curve: List[Dict[str, Any]]
    params: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "symbol": self.symbol,
            "strategy": self.strategy.value,
            "start_date": self.start_date.isoformat(),
            "end_date": self.end_date.isoformat(),
            "return_pct": self.return_pct,
            "max_drawdown_pct": self.max_drawdown_pct,
            "win_rate_pct": self.win_rate_pct,
            "num_trades": self.num_trades,
            "equity_curve": self.equity_curve,
            "params": self.params,
        }
```

- [ ] **Step 1.4: Run tests — all must pass**

```bash
cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-backtest/backend
python3 -m pytest tests/unit/test_backtest_entity.py -v
```

Expected: `5 passed`

- [ ] **Step 1.5: Commit**

```bash
cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-backtest
git add backend/src/domain/entities/backtest.py backend/tests/unit/test_backtest_entity.py
git commit -m "feat: add BacktestRequest + BacktestResult domain entities"
```

---

## Task 2: BacktestingService (wraps backtesting.py, SMA + RSI strategies)

**Files:**
- Create: `backend/src/infrastructure/external/backtesting_service.py`
- Create: `backend/tests/unit/test_backtesting_service.py`

- [ ] **Step 2.1: Install backtesting.py**

```bash
cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-backtest/backend
pip install backtesting
```

Verify:

```bash
python3 -c "import backtesting; print(backtesting.__version__)"
```

- [ ] **Step 2.2: Write the failing tests**

Create `backend/tests/unit/test_backtesting_service.py`:

```python
"""Tests for BacktestingService"""
from datetime import date
import pytest
from unittest.mock import patch, MagicMock
import pandas as pd
import numpy as np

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
        rows.append({
            "timestamp": (base + timedelta(days=i)).isoformat(),
            "open": round(open_, 2),
            "high": round(high, 2),
            "low": round(low, 2),
            "close": round(close, 2),
            "volume": int(rng.integers(1_000_000, 5_000_000)),
        })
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
    curve = pd.DataFrame({"Equity": np.linspace(10000, 15000, 300)},
                         index=pd.date_range("2023-01-01", periods=300))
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
```

- [ ] **Step 2.3: Run tests to confirm failure**

```bash
cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-backtest/backend
python3 -m pytest tests/unit/test_backtesting_service.py -v
```

Expected: `ModuleNotFoundError: No module named 'src.infrastructure.external.backtesting_service'`

- [ ] **Step 2.4: Implement BacktestingService**

Create `backend/src/infrastructure/external/backtesting_service.py`:

```python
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
        self.sma_fast = self.I(lambda c, n: pd.Series(c).rolling(n).mean().values,
                               close, self.fast)
        self.sma_slow = self.I(lambda c, n: pd.Series(c).rolling(n).mean().values,
                               close, self.slow)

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
            raise ValueError(
                f"insufficient data: need at least {_MIN_ROWS} candles, got {len(df)}"
            )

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
        win_rate_pct = float(win_rate_raw) if win_rate_raw is not None and not (
            isinstance(win_rate_raw, float) and np.isnan(win_rate_raw)
        ) else 0.0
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
        df = df.rename(columns={
            "open": "Open",
            "high": "High",
            "low": "Low",
            "close": "Close",
            "volume": "Volume",
        })
        # Keep only the required columns in the required order
        df = df[["Open", "High", "Low", "Close", "Volume"]]
        df = df.astype({
            "Open": float,
            "High": float,
            "Low": float,
            "Close": float,
            "Volume": float,
        })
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

    def _resolve_strategy(
        self, request: BacktestRequest
    ):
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
```

- [ ] **Step 2.5: Run tests — all must pass**

```bash
cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-backtest/backend
python3 -m pytest tests/unit/test_backtesting_service.py -v
```

Expected: `6 passed`

- [ ] **Step 2.6: Commit**

```bash
cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-backtest
git add backend/src/infrastructure/external/backtesting_service.py \
        backend/tests/unit/test_backtesting_service.py
git commit -m "feat: add BacktestingService with SMA crossover and RSI strategies"
```

---

## Task 3: RunBacktestUseCase

**Files:**
- Create: `backend/src/application/use_cases/run_backtest_use_case.py`
- Create: `backend/tests/unit/test_run_backtest_use_case.py`

- [ ] **Step 3.1: Write the failing tests**

Create `backend/tests/unit/test_run_backtest_use_case.py`:

```python
"""Tests for RunBacktestUseCase"""
from datetime import date
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from src.domain.entities.backtest import BacktestRequest, BacktestResult, StrategyType
from src.application.use_cases.run_backtest_use_case import RunBacktestUseCase


def _make_fake_ohlcv(n: int = 150) -> list:
    from datetime import timedelta
    base = date(2023, 1, 2)
    return [
        {
            "timestamp": (base + timedelta(days=i)).isoformat(),
            "open": 100.0 + i * 0.1,
            "high": 101.0 + i * 0.1,
            "low": 99.0 + i * 0.1,
            "close": 100.5 + i * 0.1,
            "volume": 1_000_000,
        }
        for i in range(n)
    ]


def _make_fake_result() -> BacktestResult:
    return BacktestResult(
        symbol="AAPL",
        strategy=StrategyType.SMA_CROSSOVER,
        start_date=date(2023, 1, 2),
        end_date=date(2023, 7, 1),
        return_pct=12.5,
        max_drawdown_pct=-4.2,
        win_rate_pct=60.0,
        num_trades=8,
        equity_curve=[{"date": "2023-01-02", "equity": 10000.0}],
        params={"fast": 10, "slow": 50},
    )


@pytest.mark.asyncio
async def test_execute_calls_yahoo_and_service():
    mock_yahoo = AsyncMock()
    mock_yahoo.get_historical_data.return_value = _make_fake_ohlcv(150)

    mock_service = MagicMock()
    mock_service.run.return_value = _make_fake_result()

    use_case = RunBacktestUseCase(yahoo_client=mock_yahoo, backtesting_service=mock_service)

    req = BacktestRequest(
        symbol="AAPL",
        strategy=StrategyType.SMA_CROSSOVER,
        start_date=date(2023, 1, 2),
        end_date=date(2023, 7, 1),
    )

    result = await use_case.execute(req)

    mock_yahoo.get_historical_data.assert_awaited_once()
    call_args = mock_yahoo.get_historical_data.await_args
    assert call_args.args[0] == "AAPL"

    mock_service.run.assert_called_once()
    assert isinstance(result, BacktestResult)
    assert result.return_pct == 12.5


@pytest.mark.asyncio
async def test_execute_raises_when_no_data():
    mock_yahoo = AsyncMock()
    mock_yahoo.get_historical_data.return_value = []

    mock_service = MagicMock()

    use_case = RunBacktestUseCase(yahoo_client=mock_yahoo, backtesting_service=mock_service)

    req = BacktestRequest(
        symbol="FAKE",
        strategy=StrategyType.SMA_CROSSOVER,
        start_date=date(2023, 1, 2),
        end_date=date(2023, 7, 1),
    )

    with pytest.raises(ValueError, match="No historical data"):
        await use_case.execute(req)


@pytest.mark.asyncio
async def test_execute_passes_correct_period_to_yahoo():
    mock_yahoo = AsyncMock()
    mock_yahoo.get_historical_data.return_value = _make_fake_ohlcv(150)

    mock_service = MagicMock()
    mock_service.run.return_value = _make_fake_result()

    use_case = RunBacktestUseCase(yahoo_client=mock_yahoo, backtesting_service=mock_service)

    req = BacktestRequest(
        symbol="AAPL",
        strategy=StrategyType.SMA_CROSSOVER,
        start_date=date(2020, 1, 1),
        end_date=date(2023, 12, 31),
    )

    await use_case.execute(req)

    # Period should be "max" for date ranges over 2 years
    call_args = mock_yahoo.get_historical_data.await_args
    period_arg = call_args.args[1]
    assert period_arg == "max"
```

- [ ] **Step 3.2: Run tests to confirm failure**

```bash
cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-backtest/backend
python3 -m pytest tests/unit/test_run_backtest_use_case.py -v
```

Expected: `ModuleNotFoundError: No module named 'src.application.use_cases.run_backtest_use_case'`

- [ ] **Step 3.3: Implement RunBacktestUseCase**

Create `backend/src/application/use_cases/run_backtest_use_case.py`:

```python
"""RunBacktestUseCase — fetch OHLCV data then delegate to BacktestingService."""
from __future__ import annotations

import logging
from datetime import date, timedelta
from typing import TYPE_CHECKING

from src.domain.entities.backtest import BacktestRequest, BacktestResult

if TYPE_CHECKING:
    from src.infrastructure.external.yahoo_finance import YahooFinanceClient
    from src.infrastructure.external.backtesting_service import BacktestingService

logger = logging.getLogger(__name__)


def _choose_period(start_date: date, end_date: date) -> str:
    """
    Map the requested date range to a Yahoo Finance period string.

    Yahoo Finance accepted period values: 1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, max
    We use 'max' for anything over 2 years so we always get enough data.
    """
    delta_days = (end_date - start_date).days
    if delta_days <= 30:
        return "1mo"
    if delta_days <= 90:
        return "3mo"
    if delta_days <= 180:
        return "6mo"
    if delta_days <= 365:
        return "1y"
    if delta_days <= 730:
        return "2y"
    return "max"


class RunBacktestUseCase:
    """
    Application-layer use case for running a backtest.

    Orchestrates:
    1. Fetching historical OHLCV data from Yahoo Finance.
    2. Delegating computation to BacktestingService.
    3. Returning a BacktestResult domain entity.
    """

    def __init__(
        self,
        yahoo_client: "YahooFinanceClient",
        backtesting_service: "BacktestingService",
    ) -> None:
        self._yahoo = yahoo_client
        self._svc = backtesting_service

    async def execute(self, request: BacktestRequest) -> BacktestResult:
        """
        Run the requested backtest and return results.

        Raises
        ------
        ValueError
            If Yahoo Finance returns no data for the symbol / period.
        RuntimeError
            If the backtesting engine fails.
        """
        period = _choose_period(request.start_date, request.end_date)
        logger.info(
            "Fetching historical data for %s, period=%s", request.symbol, period
        )

        rows = await self._yahoo.get_historical_data(
            request.symbol, period, "1d"
        )

        if not rows:
            raise ValueError(
                f"No historical data returned for symbol '{request.symbol}' "
                f"with period '{period}'"
            )

        logger.info(
            "Running %s backtest on %d candles for %s",
            request.strategy.value,
            len(rows),
            request.symbol,
        )

        try:
            result = self._svc.run(request, rows)
        except ValueError:
            raise
        except Exception as exc:
            raise RuntimeError(
                f"Backtesting engine error for {request.symbol}: {exc}"
            ) from exc

        logger.info(
            "Backtest complete: %s return=%.2f%% trades=%d",
            request.symbol,
            result.return_pct,
            result.num_trades,
        )
        return result
```

- [ ] **Step 3.4: Run tests — all must pass**

```bash
cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-backtest/backend
python3 -m pytest tests/unit/test_run_backtest_use_case.py -v
```

Expected: `3 passed`

- [ ] **Step 3.5: Commit**

```bash
cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-backtest
git add backend/src/application/use_cases/run_backtest_use_case.py \
        backend/tests/unit/test_run_backtest_use_case.py
git commit -m "feat: add RunBacktestUseCase"
```

---

## Task 4: API endpoints (POST /backtest + GET /backtest/{task_id})

**Files:**
- Create: `backend/src/presentation/api/backtest.py`
- Modify: `backend/src/presentation/api/__init__.py`

- [ ] **Step 4.1: Create the backtest router**

Create `backend/src/presentation/api/backtest.py`:

```python
"""Backtest API endpoints

POST /api/v1/backtest   — submit a backtest, returns task_id immediately
GET  /api/v1/backtest/{task_id} — poll for status + results
"""
from __future__ import annotations

import logging
from datetime import date
from typing import Any, Dict, List, Optional

from celery.result import AsyncResult
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, field_validator

from src.presentation.middleware.auth import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter()


# ---------------------------------------------------------------------------
# Request / Response schemas
# ---------------------------------------------------------------------------

class BacktestRequest(BaseModel):
    symbol: str = Field(..., min_length=1, max_length=10, description="Ticker symbol, e.g. AAPL")
    strategy: str = Field(..., description="'sma_crossover' or 'rsi'")
    params: Dict[str, Any] = Field(default_factory=dict, description="Strategy parameters")
    start_date: date = Field(..., description="Backtest start date (YYYY-MM-DD)")
    end_date: date = Field(..., description="Backtest end date (YYYY-MM-DD)")

    @field_validator("strategy")
    @classmethod
    def validate_strategy(cls, v: str) -> str:
        allowed = {"sma_crossover", "rsi"}
        if v not in allowed:
            raise ValueError(f"strategy must be one of {allowed}")
        return v

    @field_validator("end_date")
    @classmethod
    def validate_date_range(cls, v: date, info) -> date:
        start = info.data.get("start_date")
        if start and v <= start:
            raise ValueError("end_date must be after start_date")
        return v


class BacktestSubmitResponse(BaseModel):
    task_id: str
    status: str = "pending"
    message: str = "Backtest queued"


class EquityPoint(BaseModel):
    date: str
    equity: float


class BacktestResultPayload(BaseModel):
    symbol: str
    strategy: str
    start_date: str
    end_date: str
    return_pct: float
    max_drawdown_pct: float
    win_rate_pct: float
    num_trades: int
    equity_curve: List[EquityPoint]
    params: Dict[str, Any]


class BacktestStatusResponse(BaseModel):
    task_id: str
    status: str                              # pending | running | completed | failed
    result: Optional[BacktestResultPayload] = None
    error: Optional[str] = None


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post(
    "",
    response_model=BacktestSubmitResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Submit a backtest job",
)
async def submit_backtest(
    request: BacktestRequest,
    current_user: dict = Depends(get_current_user),
):
    """
    Submit a backtest to the Celery worker queue.
    Returns a task_id immediately; poll GET /backtest/{task_id} for results.
    """
    from src.infrastructure.scheduler.tasks import run_backtest_task

    try:
        task = run_backtest_task.delay(
            symbol=request.symbol.upper().strip(),
            strategy=request.strategy,
            params=request.params,
            start_date=request.start_date.isoformat(),
            end_date=request.end_date.isoformat(),
        )
    except Exception as exc:
        logger.error("Failed to queue backtest task: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to queue backtest job",
        )

    return BacktestSubmitResponse(task_id=task.id)


@router.get(
    "/{task_id}",
    response_model=BacktestStatusResponse,
    summary="Poll backtest status / results",
)
async def get_backtest_status(
    task_id: str,
    current_user: dict = Depends(get_current_user),
):
    """
    Poll the status of a previously submitted backtest.

    Status values:
    - `pending`   — queued but not yet started
    - `running`   — Celery worker is executing
    - `completed` — finished; `result` field is populated
    - `failed`    — error; `error` field is populated
    """
    async_result = AsyncResult(task_id)
    celery_state = async_result.state  # PENDING, STARTED, SUCCESS, FAILURE, RETRY

    _state_map = {
        "PENDING": "pending",
        "STARTED": "running",
        "RETRY": "running",
        "SUCCESS": "completed",
        "FAILURE": "failed",
    }
    api_status = _state_map.get(celery_state, "pending")

    if api_status == "completed":
        raw = async_result.result
        if not isinstance(raw, dict):
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unexpected result format from backtest worker",
            )
        if raw.get("status") == "error":
            return BacktestStatusResponse(
                task_id=task_id,
                status="failed",
                error=raw.get("error", "Unknown error"),
            )
        # Map raw equity_curve list-of-dicts to EquityPoint list
        equity_curve = [
            EquityPoint(date=pt["date"], equity=pt["equity"])
            for pt in raw.get("equity_curve", [])
        ]
        payload = BacktestResultPayload(
            symbol=raw["symbol"],
            strategy=raw["strategy"],
            start_date=raw["start_date"],
            end_date=raw["end_date"],
            return_pct=raw["return_pct"],
            max_drawdown_pct=raw["max_drawdown_pct"],
            win_rate_pct=raw["win_rate_pct"],
            num_trades=raw["num_trades"],
            equity_curve=equity_curve,
            params=raw.get("params", {}),
        )
        return BacktestStatusResponse(
            task_id=task_id, status="completed", result=payload
        )

    if api_status == "failed":
        error_msg = str(async_result.result) if async_result.result else "Task failed"
        return BacktestStatusResponse(
            task_id=task_id, status="failed", error=error_msg
        )

    return BacktestStatusResponse(task_id=task_id, status=api_status)
```

- [ ] **Step 4.2: Register the router**

Edit `backend/src/presentation/api/__init__.py`. Add after the `financials` import and include lines at the bottom:

```python
from .backtest import router as backtest_router
```

And in the `router.include_router(...)` block:

```python
router.include_router(backtest_router, prefix="/backtest", tags=["Backtesting"])
```

The full diff — add one import and one `include_router` call:

```diff
 from .financials import router as financials_router
+from .backtest import router as backtest_router

 router.include_router(financials_router, prefix="/stocks", tags=["Fundamentals"])
+router.include_router(backtest_router, prefix="/backtest", tags=["Backtesting"])
```

- [ ] **Step 4.3: Smoke-test the import**

```bash
cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-backtest/backend
python3 -c "from src.presentation.api import router; print('router OK')"
```

Expected: `router OK`

- [ ] **Step 4.4: Commit**

```bash
cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-backtest
git add backend/src/presentation/api/backtest.py \
        backend/src/presentation/api/__init__.py
git commit -m "feat: add POST /backtest and GET /backtest/{task_id} endpoints"
```

---

## Task 5: Celery task

**Files:**
- Modify: `backend/src/infrastructure/scheduler/tasks.py`

- [ ] **Step 5.1: Add run_backtest_task to tasks.py**

Open `backend/src/infrastructure/scheduler/tasks.py` and append the following block at the very end of the file (after the last existing task):

```python
# ============================================================================
# BACKTESTING TASK
# ============================================================================

@celery_app.task(name="run_backtest_task", bind=True, max_retries=2, default_retry_delay=30)
def run_backtest_task(
    self,
    symbol: str,
    strategy: str,
    params: dict,
    start_date: str,
    end_date: str,
):
    """
    Run a backtest in a Celery worker.

    Parameters are plain JSON-serialisable types so Celery can serialise them.
    Returns a dict that matches BacktestResult.to_dict() on success, or
    {"status": "error", "error": "<message>"} on failure.

    The Celery result backend (Redis) stores the return value; the GET endpoint
    reads it via AsyncResult(task_id).result.
    """
    logger.info(
        "run_backtest_task: symbol=%s strategy=%s start=%s end=%s",
        symbol, strategy, start_date, end_date,
    )

    from datetime import date as _date
    from src.domain.entities.backtest import BacktestRequest, StrategyType
    from src.infrastructure.external.backtesting_service import BacktestingService
    from src.infrastructure.external.yahoo_finance import YahooFinanceClient
    from src.application.use_cases.run_backtest_use_case import RunBacktestUseCase

    async def _run() -> dict:
        request = BacktestRequest(
            symbol=symbol,
            strategy=StrategyType(strategy),
            start_date=_date.fromisoformat(start_date),
            end_date=_date.fromisoformat(end_date),
            params=params or {},
        )
        yahoo_client = YahooFinanceClient()
        svc = BacktestingService()
        use_case = RunBacktestUseCase(yahoo_client=yahoo_client, backtesting_service=svc)
        result = await use_case.execute(request)
        return result.to_dict()

    try:
        return run_async(_run())
    except Exception as exc:
        logger.error("run_backtest_task failed for %s: %s", symbol, exc, exc_info=True)
        if self.request.retries < self.max_retries:
            raise self.retry(exc=exc, countdown=30 * (self.request.retries + 1))
        return {"status": "error", "error": str(exc)}
```

- [ ] **Step 5.2: Verify import is clean**

```bash
cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-backtest/backend
python3 -c "from src.infrastructure.scheduler.tasks import run_backtest_task; print('task OK')"
```

Expected: `task OK`

- [ ] **Step 5.3: Commit**

```bash
cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-backtest
git add backend/src/infrastructure/scheduler/tasks.py
git commit -m "feat: add run_backtest_task Celery task"
```

---

## Task 6: Frontend TypeScript types + BacktestRepository

**Files:**
- Create: `frontend/src/domain/entities/Backtest.ts`
- Create: `frontend/src/infrastructure/repositories/BacktestRepository.ts`

- [ ] **Step 6.1: Create TypeScript entity types**

Create `frontend/src/domain/entities/Backtest.ts`:

```typescript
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
```

- [ ] **Step 6.2: Create BacktestRepository**

Create `frontend/src/infrastructure/repositories/BacktestRepository.ts`:

```typescript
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
```

- [ ] **Step 6.3: TypeScript type-check**

```bash
cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-backtest/frontend
npx tsc --noEmit
```

Expected: no errors

- [ ] **Step 6.4: Commit**

```bash
cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-backtest
git add frontend/src/domain/entities/Backtest.ts \
        frontend/src/infrastructure/repositories/BacktestRepository.ts
git commit -m "feat: add Backtest TypeScript types and BacktestRepository"
```

---

## Task 7: BacktestForm + BacktestResults components + /backtest page

**Files:**
- Create: `frontend/src/presentation/components/backtest/BacktestForm.tsx`
- Create: `frontend/src/presentation/components/backtest/BacktestResults.tsx`
- Create: `frontend/src/presentation/pages/backtest/index.tsx`

- [ ] **Step 7.1: Create BacktestForm component**

Create `frontend/src/presentation/components/backtest/BacktestForm.tsx`:

```tsx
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
```

- [ ] **Step 7.2: Create BacktestResults component**

Create `frontend/src/presentation/components/backtest/BacktestResults.tsx`:

```tsx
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
```

- [ ] **Step 7.3: Create the /backtest page**

Create `frontend/src/presentation/pages/backtest/index.tsx`:

```tsx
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
            Test trading strategies against historical data using Yahoo Finance
            OHLCV data.
          </p>
        </div>

        {/* Form */}
        <BacktestForm onSubmit={handleSubmit} isLoading={isLoading} />

        {/* Status indicator */}
        {taskId && !result && !pollError && (
          <div className="flex items-center gap-3 bg-gray-800 rounded-xl px-5 py-4 border border-gray-700">
            <div className="w-4 h-4 rounded-full border-2 border-blue-500 border-t-transparent animate-spin" />
            <span className="text-gray-300 text-sm">
              {pollStatus === "pending"
                ? "Queued — waiting for worker..."
                : "Running backtest..."}
            </span>
          </div>
        )}

        {/* Error */}
        {pollError && (
          <div className="bg-red-900/40 border border-red-700 rounded-xl px-5 py-4 text-red-300 text-sm">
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
```

- [ ] **Step 7.4: TypeScript type-check**

```bash
cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-backtest/frontend
npx tsc --noEmit
```

Expected: no errors

- [ ] **Step 7.5: Commit**

```bash
cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-backtest
git add frontend/src/presentation/components/backtest/BacktestForm.tsx \
        frontend/src/presentation/components/backtest/BacktestResults.tsx \
        frontend/src/presentation/pages/backtest/index.tsx
git commit -m "feat: add BacktestForm, BacktestResults components and /backtest page"
```

---

## Task 8: Final verification

- [ ] **Step 8.1: Run all new backend tests together**

```bash
cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-backtest/backend
python3 -m pytest tests/unit/test_backtest_entity.py \
                  tests/unit/test_backtesting_service.py \
                  tests/unit/test_run_backtest_use_case.py \
                  -v
```

Expected: `14 passed, 0 failed`

- [ ] **Step 8.2: Verify full backend import chain**

```bash
cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-backtest/backend
python3 -c "
from src.domain.entities.backtest import BacktestRequest, BacktestResult, StrategyType
from src.infrastructure.external.backtesting_service import BacktestingService
from src.application.use_cases.run_backtest_use_case import RunBacktestUseCase
from src.presentation.api.backtest import router
from src.infrastructure.scheduler.tasks import run_backtest_task
print('All backend imports OK')
"
```

Expected: `All backend imports OK`

- [ ] **Step 8.3: Verify OpenAPI schema includes new routes**

```bash
cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-backtest/backend
python3 -c "
from src.main import app
paths = list(app.openapi()['paths'].keys())
backtest_paths = [p for p in paths if 'backtest' in p]
print('Backtest routes:', backtest_paths)
assert len(backtest_paths) >= 2, 'Expected at least 2 backtest routes'
print('OpenAPI check OK')
"
```

Expected output includes `/api/v1/backtest` and `/api/v1/backtest/{task_id}`

- [ ] **Step 8.4: Final TypeScript type-check**

```bash
cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-backtest/frontend
npx tsc --noEmit
```

Expected: no errors

- [ ] **Step 8.5: Final commit**

```bash
cd /Users/muhsin/Documents/personal/ai-stock-analyzer/.worktrees/feature-backtest
git status
git commit --allow-empty -m "chore: Phase 5 backtesting implementation complete"
```

---

## Implementation Notes

### backtesting.py quirks to remember

- The library requires **capitalized** column names: `Open`, `High`, `Low`, `Close`, `Volume`. The Yahoo Finance client returns lowercase — `BacktestingService._to_dataframe()` handles the rename.
- The DataFrame index **must be a `DatetimeIndex`** — set via `df.set_index("timestamp")` after `pd.to_datetime()`.
- `backtesting.py` suppresses progress output by default when `plot=False` (which is the default when not calling `bt.plot()`).
- `stats['Win Rate [%]']` returns `NaN` when there are zero trades — guard with `np.isnan()` before converting to float.
- Strategy parameters are injected as **class-level attributes** — use `type(...)` dynamic subclassing rather than instance-level injection to avoid conflicts with the library's internal attribute resolution.

### Celery result backend

The `run_backtest_task` does **not write to the database** — it returns a plain dict and relies on the Redis Celery result backend. Ensure `result_backend` is configured in `celery_app.py` (it should already be configured for existing tasks). The GET endpoint calls `AsyncResult(task_id).result` to retrieve the stored dict.

### Equity curve sampling

The equity curve from `stats['_equity_curve']` can have thousands of rows for multi-year backtests. `BacktestingService._sample_equity_curve()` down-samples to at most 100 points using `iloc[::step]` where `step = max(1, n // 100)`. This keeps API response sizes small.

### Frontend polling

The `/backtest` page polls every 2 seconds with a maximum of 150 polls (~5 minutes). The `useEffect` cleanup function clears the interval on unmount or when a new `taskId` arrives, preventing stale-closure leaks. The pattern mirrors the existing analysis polling in `frontend/src/presentation/pages/analysis/`.
