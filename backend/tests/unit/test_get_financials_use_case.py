"""Tests for GetFinancialsUseCase"""
from datetime import date
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.application.use_cases.get_financials_use_case import GetFinancialsUseCase
from src.domain.entities.financials import Financials, FinancialStatement


def _make_financials() -> Financials:
    return Financials(
        symbol="AAPL",
        statements=[
            FinancialStatement(year=2023, revenue=383_000_000_000, free_cash_flow=99_000_000_000)
        ],
        updated_at=date(2026, 4, 24),
    )


@pytest.mark.asyncio
async def test_execute_fetches_and_caches_on_miss():
    mock_cache = AsyncMock()
    mock_cache.get.return_value = None
    mock_client = AsyncMock()
    mock_client.get_financials.return_value = _make_financials()

    use_case = GetFinancialsUseCase(cache=mock_cache, client=mock_client)
    result = await use_case.execute("AAPL")

    assert isinstance(result, Financials)
    assert result.symbol == "AAPL"
    mock_client.get_financials.assert_called_once_with("AAPL")
    mock_cache.set.assert_called_once()


@pytest.mark.asyncio
async def test_execute_returns_cached_on_hit():
    cached = _make_financials()
    mock_cache = AsyncMock()
    mock_cache.get.return_value = cached.to_dict()
    mock_client = AsyncMock()

    use_case = GetFinancialsUseCase(cache=mock_cache, client=mock_client)
    result = await use_case.execute("AAPL")

    assert isinstance(result, Financials)
    assert result.symbol == "AAPL"
    mock_client.get_financials.assert_not_called()


@pytest.mark.asyncio
async def test_execute_works_without_cache():
    mock_client = AsyncMock()
    mock_client.get_financials.return_value = _make_financials()

    use_case = GetFinancialsUseCase(cache=None, client=mock_client)
    result = await use_case.execute("AAPL")

    assert isinstance(result, Financials)
    mock_client.get_financials.assert_called_once_with("AAPL")
