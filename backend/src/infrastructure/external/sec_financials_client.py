"""SEC EDGAR XBRL financials client"""
import logging
from typing import Any, Dict, List, Optional

import httpx

from src.domain.entities.financials import Financials, FinancialStatement

logger = logging.getLogger(__name__)

_TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
_FACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
_HEADERS = {"User-Agent": "ai-stock-analyzer contact@example.com"}

# Module-level CIK cache (reset on process restart)
_cik_cache: Dict[str, Optional[int]] = {}


def _extract_annual_values(facts: dict, concept: str) -> Dict[int, int]:
    """Extract most recent 10-K value per fiscal year for a concept."""
    try:
        units = facts["facts"]["us-gaap"][concept]["units"]["USD"]
    except KeyError:
        return {}
    by_year: Dict[int, int] = {}
    for entry in units:
        if entry.get("form") != "10-K":
            continue
        year = int(entry["end"][:4])
        by_year[year] = entry["val"]  # last-seen wins (most recently filed)
    return by_year


class SECFinancialsClient:
    async def _get_cik(self, symbol: str) -> Optional[int]:
        """Resolve ticker symbol to SEC CIK number."""
        symbol_upper = symbol.upper()
        if symbol_upper in _cik_cache:
            return _cik_cache[symbol_upper]
        try:
            async with httpx.AsyncClient(headers=_HEADERS, timeout=15) as client:
                resp = await client.get(_TICKERS_URL)
                resp.raise_for_status()
                data = resp.json()
            for entry in data.values():
                if entry.get("ticker", "").upper() == symbol_upper:
                    cik = int(entry["cik_str"])
                    _cik_cache[symbol_upper] = cik
                    return cik
        except Exception as e:
            logger.warning("CIK lookup failed for %s: %s", symbol, e)
        _cik_cache[symbol_upper] = None
        return None

    async def get_financials(self, symbol: str) -> Optional[Financials]:
        """Fetch last 5 years of annual financial statements from SEC EDGAR."""
        cik = await self._get_cik(symbol)
        if cik is None:
            logger.warning("No CIK found for symbol %s", symbol)
            return None

        cik_padded = str(cik).zfill(10)
        url = _FACTS_URL.format(cik=cik_padded)
        try:
            async with httpx.AsyncClient(headers=_HEADERS, timeout=30) as client:
                resp = await client.get(url)
                resp.raise_for_status()
                facts = resp.json()
        except Exception as e:
            logger.error("EDGAR facts fetch failed for %s (CIK %s): %s", symbol, cik, e)
            return None

        # Extract concept values by year
        revenue = _extract_annual_values(
            facts,
            "RevenueFromContractWithCustomerExcludingAssessedTax",
        ) or _extract_annual_values(facts, "Revenues")
        net_income = _extract_annual_values(facts, "NetIncomeLoss")
        ocf = _extract_annual_values(facts, "NetCashProvidedByUsedInOperatingActivities")
        capex = _extract_annual_values(facts, "PaymentsToAcquirePropertyPlantAndEquipment")
        total_assets = _extract_annual_values(facts, "Assets")
        long_term_debt = _extract_annual_values(facts, "LongTermDebt")
        cash = _extract_annual_values(facts, "CashAndCashEquivalentsAtCarryingValue")

        # Build statements for years present in at least one key metric
        all_years = sorted(
            set(revenue) | set(net_income) | set(ocf),
            reverse=True,
        )[:5]

        statements = []
        for year in all_years:
            ocf_val = ocf.get(year)
            capex_val = capex.get(year, 0)
            fcf = (ocf_val - capex_val) if ocf_val is not None else None
            statements.append(
                FinancialStatement(
                    year=year,
                    revenue=revenue.get(year),
                    net_income=net_income.get(year),
                    operating_cash_flow=ocf_val,
                    free_cash_flow=fcf,
                    total_assets=total_assets.get(year),
                    total_debt=long_term_debt.get(year),
                    cash_and_equivalents=cash.get(year),
                )
            )

        if not statements:
            logger.warning("No annual statements parsed for %s", symbol)
            return None

        return Financials(symbol=symbol.upper(), statements=statements)
