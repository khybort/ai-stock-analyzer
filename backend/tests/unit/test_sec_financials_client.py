"""Tests for SECFinancialsClient"""
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.domain.entities.financials import Financials
from src.infrastructure.external.sec_financials_client import SECFinancialsClient

MOCK_TICKERS = {
    "0": {"cik_str": 320193, "ticker": "AAPL", "title": "Apple Inc."},
    "1": {"cik_str": 789019, "ticker": "MSFT", "title": "Microsoft Corp"},
}

MOCK_COMPANY_FACTS = {
    "cik": 320193,
    "entityName": "Apple Inc.",
    "facts": {
        "us-gaap": {
            "RevenueFromContractWithCustomerExcludingAssessedTax": {
                "units": {
                    "USD": [
                        {
                            "end": "2023-09-30",
                            "val": 383285000000,
                            "form": "10-K",
                            "accn": "x",
                            "filed": "2023-11-03",
                        },
                        {
                            "end": "2022-09-30",
                            "val": 394328000000,
                            "form": "10-K",
                            "accn": "y",
                            "filed": "2022-10-28",
                        },
                    ]
                }
            },
            "NetIncomeLoss": {
                "units": {
                    "USD": [
                        {
                            "end": "2023-09-30",
                            "val": 96995000000,
                            "form": "10-K",
                            "accn": "x",
                            "filed": "2023-11-03",
                        },
                    ]
                }
            },
            "NetCashProvidedByUsedInOperatingActivities": {
                "units": {
                    "USD": [
                        {
                            "end": "2023-09-30",
                            "val": 110543000000,
                            "form": "10-K",
                            "accn": "x",
                            "filed": "2023-11-03",
                        },
                    ]
                }
            },
            "PaymentsToAcquirePropertyPlantAndEquipment": {
                "units": {
                    "USD": [
                        {
                            "end": "2023-09-30",
                            "val": 10959000000,
                            "form": "10-K",
                            "accn": "x",
                            "filed": "2023-11-03",
                        },
                    ]
                }
            },
            "Assets": {
                "units": {
                    "USD": [
                        {
                            "end": "2023-09-30",
                            "val": 352583000000,
                            "form": "10-K",
                            "accn": "x",
                            "filed": "2023-11-03",
                        },
                    ]
                }
            },
            "LongTermDebt": {
                "units": {
                    "USD": [
                        {
                            "end": "2023-09-30",
                            "val": 95281000000,
                            "form": "10-K",
                            "accn": "x",
                            "filed": "2023-11-03",
                        },
                    ]
                }
            },
            "CashAndCashEquivalentsAtCarryingValue": {
                "units": {
                    "USD": [
                        {
                            "end": "2023-09-30",
                            "val": 29965000000,
                            "form": "10-K",
                            "accn": "x",
                            "filed": "2023-11-03",
                        },
                    ]
                }
            },
        }
    },
}


@pytest.mark.asyncio
async def test_get_financials_returns_statements():
    client = SECFinancialsClient()

    mock_resp_tickers = MagicMock()
    mock_resp_tickers.json.return_value = MOCK_TICKERS
    mock_resp_tickers.raise_for_status = MagicMock()

    mock_resp_facts = MagicMock()
    mock_resp_facts.json.return_value = MOCK_COMPANY_FACTS
    mock_resp_facts.raise_for_status = MagicMock()

    mock_client = AsyncMock()
    mock_client.get = AsyncMock(side_effect=[mock_resp_tickers, mock_resp_facts])
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with patch(
        "src.infrastructure.external.sec_financials_client.httpx.AsyncClient",
        return_value=mock_client,
    ):
        result = await client.get_financials("AAPL")

    assert isinstance(result, Financials)
    assert result.symbol == "AAPL"
    assert len(result.statements) == 2
    stmt = result.statements[0]
    assert stmt.year == 2023
    assert stmt.revenue == 383285000000
    assert stmt.free_cash_flow == 110543000000 - 10959000000  # OCF - CapEx


@pytest.mark.asyncio
async def test_get_financials_returns_none_for_unknown_symbol():
    client = SECFinancialsClient()

    mock_resp_tickers = MagicMock()
    mock_resp_tickers.json.return_value = MOCK_TICKERS
    mock_resp_tickers.raise_for_status = MagicMock()

    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value=mock_resp_tickers)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with patch(
        "src.infrastructure.external.sec_financials_client.httpx.AsyncClient",
        return_value=mock_client,
    ):
        result = await client.get_financials("UNKNOWN_TICKER_XYZ")

    assert result is None
