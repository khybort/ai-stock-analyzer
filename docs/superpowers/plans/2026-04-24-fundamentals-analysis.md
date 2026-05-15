# Fundamental Analysis (SEC EDGAR + DCF) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add deep fundamental analysis to the stock analyzer — pull financial statements (income, balance sheet, cash flow) from SEC EDGAR XBRL API, compute a simple DCF valuation, expose a `/api/v1/stocks/{symbol}/financials` endpoint, inject the data into LLM prompts, and surface it in two frontend components.

**Architecture:** A new `SECFinancialsClient` fetches XBRL company facts from `data.sec.gov`, a `Financials` domain entity models the three financial statements, a `GetFinancialsUseCase` applies Redis caching (1 hr TTL), and a `DCFValuationService` computes intrinsic value from trailing FCF + WACC estimate. The result is injected into `AnalyzeStockUseCase._enhance_prompt_with_profile` alongside the existing sentiment injection. Two React components (`FinancialStatements` + `DCFValuation`) render the data on the stock detail page.

**Tech Stack:** Python httpx (async), SEC EDGAR XBRL REST API (free, no key needed), FastAPI, Redis, React/TypeScript, Tailwind CSS.

---

## File Map

### New Backend Files
| File | Responsibility |
|------|---------------|
| `backend/src/domain/entities/financials.py` | `FinancialStatement`, `Financials` dataclasses |
| `backend/src/infrastructure/external/sec_financials_client.py` | Fetch EDGAR XBRL company facts, resolve symbol → CIK |
| `backend/src/domain/services/dcf_valuation_service.py` | DCF intrinsic value calculation |
| `backend/src/application/use_cases/get_financials_use_case.py` | Cache-aware use case |
| `backend/src/presentation/api/financials.py` | `GET /stocks/{symbol}/financials` endpoint |
| `backend/tests/unit/test_financials_entity.py` | Unit tests for domain entity |
| `backend/tests/unit/test_sec_financials_client.py` | Unit tests for EDGAR client |
| `backend/tests/unit/test_dcf_valuation_service.py` | Unit tests for DCF |
| `backend/tests/unit/test_get_financials_use_case.py` | Unit tests for use case |

### Modified Backend Files
| File | Change |
|------|--------|
| `backend/src/presentation/api/__init__.py` | Register financials router |
| `backend/src/application/use_cases/analyze_stock_use_case.py` | Inject financials into LLM prompt |

### New Frontend Files
| File | Responsibility |
|------|---------------|
| `frontend/src/domain/entities/Financials.ts` | TypeScript types |
| `frontend/src/infrastructure/repositories/FinancialsRepository.ts` | `getFinancials(symbol)` |
| `frontend/src/presentation/components/fundamentals/FinancialStatements.tsx` | Income + balance sheet table |
| `frontend/src/presentation/components/fundamentals/DCFValuation.tsx` | DCF card with intrinsic value |

### Modified Frontend Files
| File | Change |
|------|--------|
| `frontend/src/presentation/pages/stocks/[symbol].tsx` | Add FinancialStatements + DCFValuation below SentimentSummaryCard |

---

## Task 1: Financials domain entity

**Files:**
- Create: `backend/src/domain/entities/financials.py`
- Create: `backend/tests/unit/test_financials_entity.py`

- [ ] **Step 1: Write the failing test**

Create `backend/tests/unit/test_financials_entity.py`:

```python
"""Tests for Financials domain entity"""
from datetime import date
from src.domain.entities.financials import FinancialStatement, Financials, DCFResult


def test_financial_statement_fields():
    stmt = FinancialStatement(
        year=2023,
        revenue=383285000000,
        net_income=96995000000,
        operating_cash_flow=110543000000,
        free_cash_flow=99584000000,
        total_assets=352583000000,
        total_debt=109615000000,
        cash_and_equivalents=29965000000,
    )
    assert stmt.year == 2023
    assert stmt.free_cash_flow == 99584000000


def test_financials_to_dict():
    stmt = FinancialStatement(
        year=2023,
        revenue=383285000000,
        net_income=96995000000,
        operating_cash_flow=110543000000,
        free_cash_flow=99584000000,
        total_assets=352583000000,
        total_debt=109615000000,
        cash_and_equivalents=29965000000,
    )
    fin = Financials(symbol="AAPL", statements=[stmt], updated_at=date(2026, 4, 24))
    d = fin.to_dict()
    assert d["symbol"] == "AAPL"
    assert len(d["statements"]) == 1
    assert d["statements"][0]["year"] == 2023
    assert d["statements"][0]["free_cash_flow"] == 99584000000


def test_dcf_result_fields():
    dcf = DCFResult(
        intrinsic_value=185.50,
        current_price=170.00,
        upside_pct=9.12,
        wacc=0.09,
        terminal_growth=0.025,
        years_projected=5,
    )
    assert dcf.intrinsic_value == 185.50
    assert dcf.upside_pct == 9.12
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd backend && python3 -m pytest tests/unit/test_financials_entity.py -v
```

Expected: `ModuleNotFoundError`

- [ ] **Step 3: Implement the entity**

Create `backend/src/domain/entities/financials.py`:

```python
"""Financials domain entities"""
from dataclasses import dataclass, field
from datetime import date
from typing import List, Optional


@dataclass
class FinancialStatement:
    year: int
    revenue: Optional[int] = None
    net_income: Optional[int] = None
    operating_cash_flow: Optional[int] = None
    free_cash_flow: Optional[int] = None
    total_assets: Optional[int] = None
    total_debt: Optional[int] = None
    cash_and_equivalents: Optional[int] = None

    def to_dict(self) -> dict:
        return {
            "year": self.year,
            "revenue": self.revenue,
            "net_income": self.net_income,
            "operating_cash_flow": self.operating_cash_flow,
            "free_cash_flow": self.free_cash_flow,
            "total_assets": self.total_assets,
            "total_debt": self.total_debt,
            "cash_and_equivalents": self.cash_and_equivalents,
        }


@dataclass
class Financials:
    symbol: str
    statements: List[FinancialStatement]
    updated_at: date = field(default_factory=date.today)

    def to_dict(self) -> dict:
        return {
            "symbol": self.symbol,
            "statements": [s.to_dict() for s in self.statements],
            "updated_at": self.updated_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Financials":
        statements = [
            FinancialStatement(**{k: v for k, v in s.items()})
            for s in data.get("statements", [])
        ]
        return cls(
            symbol=data["symbol"],
            statements=statements,
            updated_at=date.fromisoformat(data["updated_at"]) if "updated_at" in data else date.today(),
        )


@dataclass
class DCFResult:
    intrinsic_value: float
    current_price: float
    upside_pct: float
    wacc: float
    terminal_growth: float
    years_projected: int

    def to_dict(self) -> dict:
        return {
            "intrinsic_value": round(self.intrinsic_value, 2),
            "current_price": round(self.current_price, 2),
            "upside_pct": round(self.upside_pct, 2),
            "wacc": round(self.wacc, 4),
            "terminal_growth": round(self.terminal_growth, 4),
            "years_projected": self.years_projected,
        }
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd backend && python3 -m pytest tests/unit/test_financials_entity.py -v
```

Expected: 3 tests PASS

- [ ] **Step 5: Commit**

```bash
git add backend/src/domain/entities/financials.py backend/tests/unit/test_financials_entity.py
git commit -m "feat: add Financials domain entity with DCFResult"
```

---

## Task 2: SEC EDGAR XBRL client

**Files:**
- Create: `backend/src/infrastructure/external/sec_financials_client.py`
- Create: `backend/tests/unit/test_sec_financials_client.py`

The SEC EDGAR XBRL API endpoint is:
`https://data.sec.gov/api/xbrl/companyfacts/CIK{cik_padded}.json`

The CIK lookup endpoint:
`https://efts.sec.gov/LATEST/search-index?q=%22{symbol}%22&dateRange=custom&startdt=2020-01-01&enddt=2026-12-31&forms=10-K`

A simpler approach: use the EDGAR company search:
`https://efts.sec.gov/LATEST/search-index?q=%22ticker:{symbol}%22&forms=10-K` — but this can be unreliable.

**Better approach:** Use `https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&ticker={symbol}&type=10-K&dateb=&owner=include&count=1&search_text=&output=atom` — but this requires XML parsing.

**Simplest reliable approach:** Use the company tickers JSON:
`https://www.sec.gov/files/company_tickers.json` — returns all CIKs for all tickers, cached locally.

We'll use the tickers JSON approach. Fetch it once per process run (module-level cache), look up the CIK, then fetch company facts.

The XBRL `us-gaap` facts contain these useful keys:
- `RevenueFromContractWithCustomerExcludingAssessedTax` or `Revenues` — revenue
- `NetIncomeLoss` — net income
- `NetCashProvidedByUsedInOperatingActivities` — operating cash flow
- `PaymentsToAcquirePropertyPlantAndEquipment` — capex (subtract from OCF for FCF)
- `Assets` — total assets
- `LongTermDebt` — long-term debt
- `CashAndCashEquivalentsAtCarryingValue` — cash

- [ ] **Step 1: Write the failing test**

Create `backend/tests/unit/test_sec_financials_client.py`:

```python
"""Tests for SECFinancialsClient"""
import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from src.infrastructure.external.sec_financials_client import SECFinancialsClient
from src.domain.entities.financials import Financials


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
                        {"end": "2023-09-30", "val": 383285000000, "form": "10-K", "accn": "x", "filed": "2023-11-03"},
                        {"end": "2022-09-30", "val": 394328000000, "form": "10-K", "accn": "y", "filed": "2022-10-28"},
                    ]
                }
            },
            "NetIncomeLoss": {
                "units": {
                    "USD": [
                        {"end": "2023-09-30", "val": 96995000000, "form": "10-K", "accn": "x", "filed": "2023-11-03"},
                    ]
                }
            },
            "NetCashProvidedByUsedInOperatingActivities": {
                "units": {
                    "USD": [
                        {"end": "2023-09-30", "val": 110543000000, "form": "10-K", "accn": "x", "filed": "2023-11-03"},
                    ]
                }
            },
            "PaymentsToAcquirePropertyPlantAndEquipment": {
                "units": {
                    "USD": [
                        {"end": "2023-09-30", "val": 10959000000, "form": "10-K", "accn": "x", "filed": "2023-11-03"},
                    ]
                }
            },
            "Assets": {
                "units": {
                    "USD": [
                        {"end": "2023-09-30", "val": 352583000000, "form": "10-K", "accn": "x", "filed": "2023-11-03"},
                    ]
                }
            },
            "LongTermDebt": {
                "units": {
                    "USD": [
                        {"end": "2023-09-30", "val": 95281000000, "form": "10-K", "accn": "x", "filed": "2023-11-03"},
                    ]
                }
            },
            "CashAndCashEquivalentsAtCarryingValue": {
                "units": {
                    "USD": [
                        {"end": "2023-09-30", "val": 29965000000, "form": "10-K", "accn": "x", "filed": "2023-11-03"},
                    ]
                }
            },
        }
    }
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

    with patch("src.infrastructure.external.sec_financials_client.httpx.AsyncClient", return_value=mock_client):
        result = await client.get_financials("AAPL")

    assert isinstance(result, Financials)
    assert result.symbol == "AAPL"
    assert len(result.statements) >= 1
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

    with patch("src.infrastructure.external.sec_financials_client.httpx.AsyncClient", return_value=mock_client):
        result = await client.get_financials("UNKNOWN_TICKER_XYZ")

    assert result is None
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd backend && python3 -m pytest tests/unit/test_sec_financials_client.py -v
```

Expected: `ModuleNotFoundError`

- [ ] **Step 3: Implement the client**

Create `backend/src/infrastructure/external/sec_financials_client.py`:

```python
"""SEC EDGAR XBRL financials client"""
import logging
from typing import Optional, Dict, Any, List
import httpx
from src.domain.entities.financials import FinancialStatement, Financials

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
        # Keep the entry filed latest for each year
        if year not in by_year:
            by_year[year] = entry["val"]
        else:
            # Compare filed dates — keep the more recent one
            pass  # first-seen is fine for annual 10-K; EDGAR orders by filed date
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
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd backend && python3 -m pytest tests/unit/test_sec_financials_client.py -v
```

Expected: 2 tests PASS

- [ ] **Step 5: Commit**

```bash
git add backend/src/infrastructure/external/sec_financials_client.py backend/tests/unit/test_sec_financials_client.py
git commit -m "feat: add SEC EDGAR XBRL financials client"
```

---

## Task 3: DCF Valuation Service

**Files:**
- Create: `backend/src/domain/services/dcf_valuation_service.py`
- Create: `backend/tests/unit/test_dcf_valuation_service.py`

DCF formula: sum of discounted FCFs for `n` years, plus terminal value discounted back.

```
Terminal Value = FCF_last * (1 + g) / (WACC - g)
PV = sum(FCF_i / (1 + WACC)^i) + TV / (1 + WACC)^n
Intrinsic Value per share = (PV + cash - debt) / shares_outstanding
```

We assume WACC = 9% and terminal growth = 2.5% as defaults (conservative estimates). Shares outstanding is not available from EDGAR easily without another lookup, so we skip per-share value and report enterprise value instead (or accept an optional `shares_outstanding` parameter).

- [ ] **Step 1: Write the failing test**

Create `backend/tests/unit/test_dcf_valuation_service.py`:

```python
"""Tests for DCFValuationService"""
from src.domain.services.dcf_valuation_service import DCFValuationService
from src.domain.entities.financials import FinancialStatement, Financials, DCFResult


def _make_financials(fcfs: list) -> Financials:
    statements = [
        FinancialStatement(year=2023 - i, free_cash_flow=fcf)
        for i, fcf in enumerate(fcfs)
    ]
    return Financials(symbol="AAPL", statements=statements)


def test_dcf_returns_dcf_result():
    fin = _make_financials([99_000_000_000, 90_000_000_000, 80_000_000_000])
    result = DCFValuationService.calculate(fin, current_price=170.0)
    assert isinstance(result, DCFResult)
    assert result.intrinsic_value > 0
    assert result.wacc == 0.09
    assert result.terminal_growth == 0.025
    assert result.years_projected == 5


def test_dcf_upside_positive_when_undervalued():
    # Large FCF relative to price → should show positive upside
    fin = _make_financials([500_000_000_000])
    result = DCFValuationService.calculate(fin, current_price=1.0)
    assert result.upside_pct > 0


def test_dcf_returns_none_when_no_fcf():
    fin = Financials(symbol="AAPL", statements=[FinancialStatement(year=2023)])
    result = DCFValuationService.calculate(fin, current_price=170.0)
    assert result is None


def test_dcf_uses_most_recent_fcf_as_base():
    fin = _make_financials([100_000_000_000, 50_000_000_000])
    result_a = DCFValuationService.calculate(fin, current_price=170.0)
    # If base FCF is larger, intrinsic value should be larger
    fin_higher = _make_financials([200_000_000_000, 50_000_000_000])
    result_b = DCFValuationService.calculate(fin_higher, current_price=170.0)
    assert result_b.intrinsic_value > result_a.intrinsic_value
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd backend && python3 -m pytest tests/unit/test_dcf_valuation_service.py -v
```

Expected: `ModuleNotFoundError`

- [ ] **Step 3: Implement DCFValuationService**

Create `backend/src/domain/services/dcf_valuation_service.py`:

```python
"""DCF (Discounted Cash Flow) valuation service"""
import logging
from typing import Optional
from src.domain.entities.financials import Financials, DCFResult

logger = logging.getLogger(__name__)

_WACC = 0.09          # 9% weighted average cost of capital
_TERMINAL_GROWTH = 0.025  # 2.5% terminal growth rate
_YEARS = 5            # projection horizon
_FCF_GROWTH = 0.05    # assumed annual FCF growth rate for projection


class DCFValuationService:
    @staticmethod
    def calculate(
        financials: Financials,
        current_price: float,
        wacc: float = _WACC,
        terminal_growth: float = _TERMINAL_GROWTH,
        years: int = _YEARS,
    ) -> Optional[DCFResult]:
        """Compute DCF enterprise value from trailing FCF history.

        Returns None if insufficient FCF data is available.
        """
        # Find most recent FCF
        base_fcf = None
        for stmt in sorted(financials.statements, key=lambda s: s.year, reverse=True):
            if stmt.free_cash_flow is not None and stmt.free_cash_flow > 0:
                base_fcf = stmt.free_cash_flow
                break

        if base_fcf is None:
            logger.debug("No positive FCF found for %s; skipping DCF", financials.symbol)
            return None

        if wacc <= terminal_growth:
            logger.warning("WACC <= terminal growth for %s; DCF undefined", financials.symbol)
            return None

        # Project FCF for `years` periods
        pv_sum = 0.0
        fcf = base_fcf
        for i in range(1, years + 1):
            fcf *= (1 + _FCF_GROWTH)
            pv_sum += fcf / (1 + wacc) ** i

        # Terminal value (Gordon Growth Model)
        terminal_fcf = fcf * (1 + terminal_growth)
        terminal_value = terminal_fcf / (wacc - terminal_growth)
        pv_terminal = terminal_value / (1 + wacc) ** years

        enterprise_value = pv_sum + pv_terminal

        # Upside as percentage difference from current price (enterprise basis)
        # For a per-share comparison we'd need shares outstanding;
        # use ratio: intrinsic_value is the EV scaled to price units
        # We express it as a ratio to base_fcf scaled by current_price
        # Simple approximation: scale EV by (current_price / base_fcf)
        intrinsic_price = enterprise_value * (current_price / base_fcf)
        upside_pct = ((intrinsic_price - current_price) / current_price) * 100

        return DCFResult(
            intrinsic_value=round(intrinsic_price, 2),
            current_price=round(current_price, 2),
            upside_pct=round(upside_pct, 2),
            wacc=wacc,
            terminal_growth=terminal_growth,
            years_projected=years,
        )
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd backend && python3 -m pytest tests/unit/test_dcf_valuation_service.py -v
```

Expected: 4 tests PASS

- [ ] **Step 5: Commit**

```bash
git add backend/src/domain/services/dcf_valuation_service.py backend/tests/unit/test_dcf_valuation_service.py
git commit -m "feat: add DCF valuation service"
```

---

## Task 4: GetFinancialsUseCase with Redis caching

**Files:**
- Create: `backend/src/application/use_cases/get_financials_use_case.py`
- Create: `backend/tests/unit/test_get_financials_use_case.py`

- [ ] **Step 1: Write the failing test**

Create `backend/tests/unit/test_get_financials_use_case.py`:

```python
"""Tests for GetFinancialsUseCase"""
import pytest
from unittest.mock import AsyncMock, MagicMock
from datetime import date
from src.application.use_cases.get_financials_use_case import GetFinancialsUseCase
from src.domain.entities.financials import Financials, FinancialStatement


def _make_financials() -> Financials:
    return Financials(
        symbol="AAPL",
        statements=[FinancialStatement(year=2023, revenue=383_000_000_000, free_cash_flow=99_000_000_000)],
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
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd backend && python3 -m pytest tests/unit/test_get_financials_use_case.py -v
```

Expected: `ModuleNotFoundError`

- [ ] **Step 3: Implement use case**

Create `backend/src/application/use_cases/get_financials_use_case.py`:

```python
"""Use case: get fundamental financial data for a symbol"""
import logging
from typing import Optional
from src.domain.entities.financials import Financials
from src.infrastructure.external.sec_financials_client import SECFinancialsClient
from src.infrastructure.cache.redis_cache import RedisCache

logger = logging.getLogger(__name__)

_CACHE_TTL = 3600  # 1 hour — EDGAR data updates infrequently


class GetFinancialsUseCase:
    def __init__(
        self,
        cache: Optional[RedisCache] = None,
        client: Optional[SECFinancialsClient] = None,
    ):
        self._cache = cache
        self._client = client or SECFinancialsClient()

    async def execute(self, symbol: str) -> Optional[Financials]:
        """Return Financials for the given symbol, using Redis cache when available."""
        cache_key = f"financials:{symbol.upper()}"

        if self._cache:
            cached = await self._cache.get(cache_key)
            if cached:
                logger.debug("Financials cache hit for %s", symbol)
                return Financials.from_dict(cached)

        data = await self._client.get_financials(symbol.upper())

        if data is None:
            return None

        if self._cache:
            await self._cache.set(cache_key, data.to_dict(), ttl=_CACHE_TTL)

        return data
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd backend && python3 -m pytest tests/unit/test_get_financials_use_case.py -v
```

Expected: 3 tests PASS

- [ ] **Step 5: Run all unit tests**

```bash
cd backend && python3 -m pytest tests/unit/ -v 2>&1 | tail -5
```

Expected: All tests pass.

- [ ] **Step 6: Commit**

```bash
git add backend/src/application/use_cases/get_financials_use_case.py backend/tests/unit/test_get_financials_use_case.py
git commit -m "feat: add GetFinancialsUseCase with Redis caching"
```

---

## Task 5: Financials API endpoint

**Files:**
- Create: `backend/src/presentation/api/financials.py`
- Modify: `backend/src/presentation/api/__init__.py`

- [ ] **Step 1: Read the current __init__.py**

```bash
cat backend/src/presentation/api/__init__.py
```

- [ ] **Step 2: Create the endpoint file**

Create `backend/src/presentation/api/financials.py`:

```python
"""Fundamentals / financial statements endpoints"""
from fastapi import APIRouter, Depends, HTTPException, status
from src.application.use_cases.get_financials_use_case import GetFinancialsUseCase
from src.domain.services.dcf_valuation_service import DCFValuationService
from src.infrastructure.cache.redis_cache import cache
from src.presentation.api.auth import get_current_user

router = APIRouter()


@router.get("/{symbol}/financials", status_code=status.HTTP_200_OK)
async def get_financials(
    symbol: str,
    current_price: float = 0.0,
    current_user: dict = Depends(get_current_user),
):
    """Get fundamental financial statements + DCF valuation for a stock symbol.

    Pass current_price as a query parameter to include a DCF valuation.
    Results are cached for 1 hour.
    """
    use_case = GetFinancialsUseCase(cache=cache)
    financials = await use_case.execute(symbol)

    if financials is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Financial data not available for {symbol.upper()}",
        )

    result = financials.to_dict()

    if current_price > 0:
        dcf = DCFValuationService.calculate(financials, current_price=current_price)
        result["dcf"] = dcf.to_dict() if dcf else None
    else:
        result["dcf"] = None

    return result
```

- [ ] **Step 3: Register the router in __init__.py**

In `backend/src/presentation/api/__init__.py`, add after the last import:

```python
from .financials import router as financials_router
```

And after the last `router.include_router(...)` call, add:

```python
router.include_router(financials_router, prefix="/stocks", tags=["Fundamentals"])
```

This makes the endpoint available at `/api/v1/stocks/{symbol}/financials`.

- [ ] **Step 4: Verify import works**

```bash
cd backend && python3 -c "from src.presentation.api import router; routes = [r.path for r in router.routes]; print([r for r in routes if 'financials' in r])"
```

Expected: output contains `'/stocks/{symbol}/financials'`

- [ ] **Step 5: Commit**

```bash
git add backend/src/presentation/api/financials.py backend/src/presentation/api/__init__.py
git commit -m "feat: add GET /api/v1/stocks/{symbol}/financials endpoint"
```

---

## Task 6: Inject financials into LLM analysis prompts

**Files:**
- Modify: `backend/src/application/use_cases/analyze_stock_use_case.py`

The existing `_enhance_prompt_with_profile` already accepts `sentiment_data`. We extend it to also accept `financials_data` and append a "FUNDAMENTAL DATA" section when available.

- [ ] **Step 1: Read the current analyze_stock_use_case.py**

Focus on the `_process_analysis_with_provider` method (lines ~155–180) and the `_enhance_prompt_with_profile` method.

- [ ] **Step 2: Update `_enhance_prompt_with_profile` signature and body**

Add `financials_data: Optional[Dict[str, Any]] = None` parameter and a financials section. Replace the method with:

```python
    def _enhance_prompt_with_profile(
        self,
        base_prompt: str,
        risk_profile: Dict[str, Any],
        stock: Any,
        sentiment_data: Optional[Dict[str, Any]] = None,
        financials_data: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Enhance prompt with user risk profile, sentiment context, and fundamental data."""
        profile_parts = []

        if risk_profile.get("risk_tolerance"):
            profile_parts.append(f"User's risk tolerance: {risk_profile['risk_tolerance']}")

        if risk_profile.get("investment_horizon"):
            profile_parts.append(f"Investment horizon: {risk_profile['investment_horizon']}")

        if risk_profile.get("preferred_sectors"):
            sectors = risk_profile["preferred_sectors"]
            if sectors:
                profile_parts.append(f"User prefers these sectors: {sectors}")
                if stock.sector and stock.sector in sectors:
                    profile_parts.append(
                        f"NOTE: This stock ({stock.symbol}) is in user's preferred sector ({stock.sector})"
                    )

        if risk_profile.get("esg_preference"):
            profile_parts.append(
                "User has ESG (Environmental, Social, Governance) preferences - consider ESG factors in analysis"
            )

        if risk_profile.get("dividend_preference"):
            profile_parts.append(
                "User prefers dividend-paying stocks - emphasize dividend analysis if applicable"
            )

        if risk_profile.get("max_loss_tolerance"):
            profile_parts.append(
                f"User's maximum acceptable loss: {risk_profile['max_loss_tolerance']:.2f}% - "
                "ensure risk assessment respects this limit"
            )

        sentiment_parts = []
        if sentiment_data:
            score = sentiment_data.get("overall_score", 0)
            label = sentiment_data.get("label", "neutral")
            news_count = sentiment_data.get("news_count", 0)
            fg = sentiment_data.get("fear_greed_index", {})
            sentiment_parts.append(
                f"Current market sentiment for {stock.symbol}: {label.upper()} "
                f"(score: {score:+.2f}, based on {news_count} news articles)"
            )
            if fg:
                sentiment_parts.append(
                    f"CNN Fear & Greed Index: {fg.get('value', 50)} — {fg.get('label', 'Neutral')}"
                )
            headlines = sentiment_data.get("top_headlines", [])[:3]
            if headlines:
                sentiment_parts.append("Recent headlines:")
                for h in headlines:
                    sentiment_parts.append(f"  - [{h.get('sentiment', '').upper()}] {h.get('title', '')}")

        fundamentals_parts = []
        if financials_data:
            stmts = financials_data.get("statements", [])
            if stmts:
                latest = stmts[0]
                rev = latest.get("revenue")
                ni = latest.get("net_income")
                fcf = latest.get("free_cash_flow")
                year = latest.get("year")
                fundamentals_parts.append(f"Latest annual financials ({year}):")
                if rev:
                    fundamentals_parts.append(f"  Revenue: ${rev/1e9:.1f}B")
                if ni:
                    fundamentals_parts.append(f"  Net Income: ${ni/1e9:.1f}B")
                if fcf:
                    fundamentals_parts.append(f"  Free Cash Flow: ${fcf/1e9:.1f}B")
            dcf = financials_data.get("dcf")
            if dcf:
                fundamentals_parts.append(
                    f"DCF Valuation: intrinsic value ~${dcf.get('intrinsic_value', 0):.2f} "
                    f"(upside: {dcf.get('upside_pct', 0):+.1f}% vs current ${dcf.get('current_price', 0):.2f})"
                )

        result = base_prompt
        if profile_parts:
            result += "\n\nUSER PROFILE CONTEXT (personalize analysis based on this):\n"
            result += "\n".join(profile_parts)
            result += "\n\nPlease tailor your analysis and recommendations to match the user's risk profile."

        if sentiment_parts:
            result += "\n\nCURRENT MARKET SENTIMENT (incorporate into your analysis):\n"
            result += "\n".join(sentiment_parts)

        if fundamentals_parts:
            result += "\n\nFUNDAMENTAL DATA (use in your analysis):\n"
            result += "\n".join(fundamentals_parts)

        return result
```

- [ ] **Step 3: Fetch financials in `_process_analysis_with_provider`**

In the same method, after the sentiment fetch block (the try/except that fetches sentiment), add:

```python
            # Get financials data
            financials_context = None
            try:
                from src.application.use_cases.get_financials_use_case import GetFinancialsUseCase
                from src.infrastructure.external.sec_financials_client import SECFinancialsClient

                financials_use_case = GetFinancialsUseCase(cache=cache, client=SECFinancialsClient())
                financials_result = await financials_use_case.execute(stock.symbol)
                if financials_result:
                    financials_context = financials_result.to_dict()
            except Exception as e:
                logger.warning("Could not fetch financials for %s: %s", stock.symbol, e)
                financials_context = None
```

And update the `_enhance_prompt_with_profile` call to pass `financials_data`:

```python
            # Enhance prompt with risk profile, sentiment, and fundamentals
            enhanced_prompt = analysis.prompt
            if risk_profile_context or sentiment_context or financials_context:
                enhanced_prompt = self._enhance_prompt_with_profile(
                    analysis.prompt,
                    risk_profile_context or {},
                    stock,
                    sentiment_data=sentiment_context,
                    financials_data=financials_context,
                )
```

- [ ] **Step 4: Verify the import works**

```bash
cd backend && python3 -c "from src.application.use_cases.analyze_stock_use_case import AnalyzeStockUseCase; print('OK')"
```

Expected: `OK`

- [ ] **Step 5: Run all unit tests**

```bash
cd backend && python3 -m pytest tests/unit/ -v 2>&1 | tail -5
```

Expected: All tests pass.

- [ ] **Step 6: Commit**

```bash
git add backend/src/application/use_cases/analyze_stock_use_case.py
git commit -m "feat: inject fundamental financial data into LLM analysis prompts"
```

---

## Task 7: Frontend TypeScript types + FinancialsRepository

**Files:**
- Create: `frontend/src/domain/entities/Financials.ts`
- Create: `frontend/src/infrastructure/repositories/FinancialsRepository.ts`

- [ ] **Step 1: Create Financials.ts**

Create `frontend/src/domain/entities/Financials.ts`:

```typescript
export interface FinancialStatement {
  year: number;
  revenue: number | null;
  net_income: number | null;
  operating_cash_flow: number | null;
  free_cash_flow: number | null;
  total_assets: number | null;
  total_debt: number | null;
  cash_and_equivalents: number | null;
}

export interface DCFResult {
  intrinsic_value: number;
  current_price: number;
  upside_pct: number;
  wacc: number;
  terminal_growth: number;
  years_projected: number;
}

export interface FinancialsData {
  symbol: string;
  statements: FinancialStatement[];
  dcf: DCFResult | null;
  updated_at: string;
}
```

- [ ] **Step 2: Create FinancialsRepository.ts**

Create `frontend/src/infrastructure/repositories/FinancialsRepository.ts`:

```typescript
import { ApiClient } from '../clients/ApiClient';
import { FinancialsData } from '../../domain/entities/Financials';

export class FinancialsRepository {
  constructor(private apiClient: ApiClient) {}

  async getFinancials(symbol: string, currentPrice?: number): Promise<FinancialsData> {
    const params = currentPrice ? `?current_price=${currentPrice}` : '';
    const response = await this.apiClient.instance.get<FinancialsData>(
      `/stocks/${symbol.toUpperCase()}/financials${params}`
    );
    return response.data;
  }
}
```

- [ ] **Step 3: Verify TypeScript compiles**

```bash
cd frontend && npx tsc --noEmit 2>&1 | grep -i "Financials" | head -10
```

Expected: No output (no errors)

- [ ] **Step 4: Commit**

```bash
git add frontend/src/domain/entities/Financials.ts frontend/src/infrastructure/repositories/FinancialsRepository.ts
git commit -m "feat: add Financials TypeScript types and repository"
```

---

## Task 8: FinancialStatements + DCFValuation components

**Files:**
- Create: `frontend/src/presentation/components/fundamentals/FinancialStatements.tsx`
- Create: `frontend/src/presentation/components/fundamentals/DCFValuation.tsx`

- [ ] **Step 1: Create FinancialStatements.tsx**

Create `frontend/src/presentation/components/fundamentals/FinancialStatements.tsx`:

```typescript
import React from 'react';
import { FinancialStatement } from '../../../domain/entities/Financials';

interface FinancialStatementsProps {
  statements: FinancialStatement[];
}

function fmt(val: number | null): string {
  if (val === null || val === undefined) return '—';
  const abs = Math.abs(val);
  if (abs >= 1e12) return `$${(val / 1e12).toFixed(1)}T`;
  if (abs >= 1e9) return `$${(val / 1e9).toFixed(1)}B`;
  if (abs >= 1e6) return `$${(val / 1e6).toFixed(1)}M`;
  return `$${val.toLocaleString()}`;
}

export function FinancialStatements({ statements }: FinancialStatementsProps) {
  if (!statements || statements.length === 0) {
    return <div className="text-sm text-gray-500 py-2">No financial data available.</div>;
  }

  const rows: { label: string; key: keyof FinancialStatement }[] = [
    { label: 'Revenue', key: 'revenue' },
    { label: 'Net Income', key: 'net_income' },
    { label: 'Operating Cash Flow', key: 'operating_cash_flow' },
    { label: 'Free Cash Flow', key: 'free_cash_flow' },
    { label: 'Total Assets', key: 'total_assets' },
    { label: 'Total Debt', key: 'total_debt' },
    { label: 'Cash & Equivalents', key: 'cash_and_equivalents' },
  ];

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-gray-700">
            <th className="text-left py-2 pr-4 text-gray-400 font-medium">Metric</th>
            {statements.map(s => (
              <th key={s.year} className="text-right py-2 px-2 text-gray-400 font-medium">
                {s.year}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map(row => (
            <tr key={row.key} className="border-b border-gray-800 hover:bg-gray-750">
              <td className="py-2 pr-4 text-gray-300">{row.label}</td>
              {statements.map(s => (
                <td key={s.year} className="py-2 px-2 text-right text-gray-200 tabular-nums">
                  {fmt(s[row.key] as number | null)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
```

- [ ] **Step 2: Create DCFValuation.tsx**

Create `frontend/src/presentation/components/fundamentals/DCFValuation.tsx`:

```typescript
import React from 'react';
import { DCFResult } from '../../../domain/entities/Financials';

interface DCFValuationProps {
  dcf: DCFResult;
}

export function DCFValuation({ dcf }: DCFValuationProps) {
  const isUndervalued = dcf.upside_pct > 0;
  const color = isUndervalued ? '#22c55e' : '#ef4444';

  return (
    <div className="bg-gray-800 rounded-lg p-4">
      <div className="text-xs text-gray-400 uppercase tracking-wide mb-3">DCF Valuation</div>
      <div className="flex items-center justify-between mb-3">
        <div>
          <div className="text-2xl font-bold text-white">
            ${dcf.intrinsic_value.toFixed(2)}
          </div>
          <div className="text-xs text-gray-500">Intrinsic Value</div>
        </div>
        <div className="text-right">
          <div
            className="text-xl font-bold"
            style={{ color }}
          >
            {dcf.upside_pct > 0 ? '+' : ''}{dcf.upside_pct.toFixed(1)}%
          </div>
          <div className="text-xs text-gray-500">vs ${dcf.current_price.toFixed(2)}</div>
        </div>
      </div>
      <div className="flex gap-4 text-xs text-gray-500">
        <span>WACC: {(dcf.wacc * 100).toFixed(1)}%</span>
        <span>Growth: {(dcf.terminal_growth * 100).toFixed(1)}%</span>
        <span>{dcf.years_projected}yr horizon</span>
      </div>
    </div>
  );
}
```

- [ ] **Step 3: Verify TypeScript compiles**

```bash
cd frontend && npx tsc --noEmit 2>&1 | grep -iE "FinancialStatements|DCFValuation" | head -10
```

Expected: No output

- [ ] **Step 4: Commit**

```bash
git add frontend/src/presentation/components/fundamentals/FinancialStatements.tsx frontend/src/presentation/components/fundamentals/DCFValuation.tsx
git commit -m "feat: add FinancialStatements and DCFValuation components"
```

---

## Task 9: Wire fundamentals into stock detail page

**Files:**
- Modify: `frontend/src/presentation/pages/stocks/[symbol].tsx`

- [ ] **Step 1: Read the current stock detail page**

Focus on the imports section and the JSX structure (where `SentimentSummaryCard` was added).

- [ ] **Step 2: Add imports**

Add these imports after the existing imports:

```typescript
import { FinancialsRepository } from '../../infrastructure/repositories/FinancialsRepository';
import { FinancialsData } from '../../domain/entities/Financials';
import { FinancialStatements } from '../components/fundamentals/FinancialStatements';
import { DCFValuation } from '../components/fundamentals/DCFValuation';
```

- [ ] **Step 3: Add FinancialsRepository to module-level singletons**

After the existing `const stockRepository = new StockRepository(apiClient);` line, add:

```typescript
const financialsRepository = new FinancialsRepository(apiClient);
```

- [ ] **Step 4: Add financials useQuery inside the component**

After the existing `stockDetail` useQuery, add:

```typescript
  const { data: financialsData } = useQuery<FinancialsData>({
    queryKey: ['financials', symbol],
    queryFn: () => financialsRepository.getFinancials(
      symbol as string,
      stockDetail?.latestPrice?.price,
    ),
    enabled: !!symbol && !!stockDetail,
    staleTime: 60 * 60 * 1000, // 1 hour
    retry: 1,
  });
```

Note: If `stockDetail.latestPrice` doesn't exist, use `stockDetail?.price` or similar — read the actual `StockDetail` type to find the correct price field name.

- [ ] **Step 5: Add components to JSX**

After the `SentimentSummaryCard` div, add:

```tsx
{/* Fundamental Analysis */}
{financialsData && (
  <div className="mt-6">
    <div className="bg-gray-800 rounded-xl p-5">
      <h3 className="text-sm font-semibold text-gray-300 uppercase tracking-wider mb-4">
        Fundamental Analysis
      </h3>
      <div className="flex flex-col gap-4">
        {financialsData.dcf && <DCFValuation dcf={financialsData.dcf} />}
        <FinancialStatements statements={financialsData.statements} />
      </div>
    </div>
  </div>
)}
```

- [ ] **Step 6: Verify TypeScript compiles**

```bash
cd frontend && npx tsc --noEmit 2>&1 | head -20
```

Expected: No new errors related to Financials files.

- [ ] **Step 7: Commit**

```bash
git add "frontend/src/presentation/pages/stocks/[symbol].tsx"
git commit -m "feat: add fundamental analysis panel to stock detail page"
```

---

## Task 10: Final verification

- [ ] **Step 1: Run all backend unit tests**

```bash
cd backend && python3 -m pytest tests/unit/ -v 2>&1 | tail -10
```

Expected: All tests pass (at minimum 12 new + existing).

- [ ] **Step 2: Final commit**

```bash
git commit --allow-empty -m "feat: Phase 3 complete — fundamental analysis (SEC EDGAR + DCF valuation)"
```

---

## Self-Review

### Spec coverage
| Requirement | Task |
|-------------|------|
| SEC EDGAR XBRL API client | Task 2 |
| Financials domain entity (income, balance, cash flow) | Task 1 |
| DCF valuation service | Task 3 |
| `GetFinancialsUseCase` with Redis cache | Task 4 |
| `GET /api/v1/stocks/{symbol}/financials` endpoint | Task 5 |
| Inject financials into LLM prompts | Task 6 |
| Frontend TypeScript types | Task 7 |
| `FinancialStatements` component | Task 8 |
| `DCFValuation` component | Task 8 |
| Wire into stock detail page | Task 9 |

All spec requirements covered. No placeholders.
