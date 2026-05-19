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
