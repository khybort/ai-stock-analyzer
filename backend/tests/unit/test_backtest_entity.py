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
    assert isinstance(d["equity_curve"], list)
