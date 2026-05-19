"""Tests for RunBacktestUseCase"""
from datetime import date
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.application.use_cases.run_backtest_use_case import RunBacktestUseCase
from src.domain.entities.backtest import BacktestRequest, BacktestResult, StrategyType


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

    use_case = RunBacktestUseCase(stock_data_client=mock_yahoo, backtesting_service=mock_service)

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

    use_case = RunBacktestUseCase(stock_data_client=mock_yahoo, backtesting_service=mock_service)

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

    use_case = RunBacktestUseCase(stock_data_client=mock_yahoo, backtesting_service=mock_service)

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
