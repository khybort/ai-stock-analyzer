"""RunBacktestUseCase — fetch OHLCV data then delegate to BacktestingService."""
from __future__ import annotations

import logging
from datetime import date, timedelta
from typing import TYPE_CHECKING

from src.domain.entities.backtest import BacktestRequest, BacktestResult

if TYPE_CHECKING:
    from src.domain.repositories.stock_data_client import IStockDataClient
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
        stock_data_client: "IStockDataClient",
        backtesting_service: "BacktestingService",
    ) -> None:
        self._yahoo = stock_data_client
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
