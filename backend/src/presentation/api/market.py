"""Market intelligence endpoints — feed the design-system hero blocks.

Endpoints:
- GET /market/indices            — major indices + sparklines
- GET /market/sector-health       — sector performance + sentiment
- GET /market/intelligence-summary — AI overview hero block
"""
from typing import Any, Dict, List, Optional
import statistics
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from src.infrastructure.cache.redis_cache import cache
from src.infrastructure.external.stock_data_factory import get_stock_data_client
from src.domain.repositories.stock_data_client import IStockDataClient
from src.presentation.middleware.auth import get_current_user

router = APIRouter(prefix="/market", tags=["Market Intelligence"])


# ---------------------------------------------------------------------------
# Response schemas
# ---------------------------------------------------------------------------
class IndexCard(BaseModel):
    symbol: str
    name: str
    value: float
    change: float
    change_pct: float = Field(..., description="Percent change as a number (e.g. 1.24)")
    sparkline: List[float] = Field(default_factory=list)


class IndicesResponse(BaseModel):
    indices: List[IndexCard]
    last_updated: str


class SectorHealth(BaseModel):
    sector: str
    change_pct: float
    sentiment: str = Field(..., description="bullish | neutral | bearish")


class SectorHealthResponse(BaseModel):
    sectors: List[SectorHealth]
    last_updated: str


class IntelligenceSummaryResponse(BaseModel):
    phase: str = Field(..., description="e.g. 'Expansive', 'Contraction'")
    confidence_pct: float
    sentiment_score: float = Field(..., description="-1.0 (bearish) to 1.0 (bullish)")
    headline: str
    body: str
    last_updated: str


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
DEFAULT_INDICES = [
    ("^GSPC", "S&P 500"),
    ("^IXIC", "NASDAQ 100"),
    ("^DJI", "DOW JONES"),
]

SECTOR_TICKERS = [
    ("Tech", "XLK"),
    ("Financials", "XLF"),
    ("Healthcare", "XLV"),
    ("Energy", "XLE"),
    ("Consumer", "XLY"),
    ("Industrials", "XLI"),
    ("Utilities", "XLU"),
    ("Materials", "XLB"),
]


def _classify_sentiment(change_pct: float) -> str:
    if change_pct >= 0.6:
        return "bullish"
    if change_pct <= -0.6:
        return "bearish"
    return "neutral"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
async def _safe_cache_get(key: str) -> Optional[Dict[str, Any]]:
    try:
        return await cache.get(key)
    except Exception:
        return None


async def _safe_cache_set(key: str, value: Dict[str, Any], ttl: int) -> None:
    try:
        await cache.set(key, value, ttl=ttl)
    except Exception:
        pass


async def _fetch_index_card(client: IStockDataClient, symbol: str, name: str) -> Optional[IndexCard]:
    """Pull a quote + a short history slice to render the sparkline."""
    quote = await client.get_quote(symbol)
    history = await client.get_historical_data(symbol, period="5d", interval="1h")
    if not quote:
        return None
    sparkline: List[float] = []
    if history:
        # history can be either a list of dicts or a dict of arrays — handle both
        if isinstance(history, list):
            sparkline = [float(p.get("close") or p.get("value") or 0.0) for p in history[-24:] if p]
        elif isinstance(history, dict):
            closes = history.get("close") or history.get("Close") or []
            sparkline = [float(c) for c in list(closes)[-24:]]
    return IndexCard(
        symbol=symbol,
        name=name,
        value=float(quote.get("price", 0.0)),
        change=float(quote.get("change", 0.0)),
        change_pct=float(quote.get("change_percent", 0.0)),
        sparkline=sparkline,
    )


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
@router.get("/indices", response_model=IndicesResponse)
async def get_market_indices(
    extra: Optional[str] = Query(default=None, description="Comma-separated additional symbols"),
    _user: dict = Depends(get_current_user),
):
    """Major market indices with sparklines — 60s cache."""
    cache_key = f"market:indices:{extra or ''}"
    cached = await _safe_cache_get(cache_key)
    if cached:
        return IndicesResponse(**cached)

    symbols = list(DEFAULT_INDICES)
    if extra:
        for s in [x.strip().upper() for x in extra.split(",") if x.strip()]:
            symbols.append((s, s))

    client = get_stock_data_client()
    cards: List[IndexCard] = []
    for sym, name in symbols:
        try:
            card = await _fetch_index_card(client, sym, name)
            if card:
                cards.append(card)
        except Exception:
            continue

    response = IndicesResponse(
        indices=cards,
        last_updated=datetime.now(timezone.utc).isoformat(),
    )
    await _safe_cache_set(cache_key, response.dict(), ttl=60)
    return response


@router.get("/sector-health", response_model=SectorHealthResponse)
async def get_sector_health(_user: dict = Depends(get_current_user)):
    """Sector ETF performance feeding the dashboard heatmap — 60s cache."""
    cache_key = "market:sector-health"
    cached = await _safe_cache_get(cache_key)
    if cached:
        return SectorHealthResponse(**cached)

    client = get_stock_data_client()
    symbols = [t for _, t in SECTOR_TICKERS]
    quotes = await client.get_multiple_quotes(symbols)

    sectors: List[SectorHealth] = []
    for label, ticker in SECTOR_TICKERS:
        q = quotes.get(ticker) or {}
        pct = float(q.get("change_percent", 0.0))
        sectors.append(
            SectorHealth(sector=label, change_pct=pct, sentiment=_classify_sentiment(pct))
        )

    response = SectorHealthResponse(
        sectors=sectors, last_updated=datetime.now(timezone.utc).isoformat()
    )
    await _safe_cache_set(cache_key, response.dict(), ttl=60)
    return response


@router.get("/intelligence-summary", response_model=IntelligenceSummaryResponse)
async def get_intelligence_summary(_user: dict = Depends(get_current_user)):
    """Aggregated market sentiment hero block — 5min cache.

    Derives a simple sentiment score from S&P + sector breadth. The LLM-driven
    `body` text is a templated summary; can be replaced with an actual model call
    once a service hook is ready.
    """
    cache_key = "market:intelligence-summary"
    cached = await _safe_cache_get(cache_key)
    if cached:
        return IntelligenceSummaryResponse(**cached)

    client = get_stock_data_client()
    sp = await client.get_quote("^GSPC")
    sector_quotes = await client.get_multiple_quotes([t for _, t in SECTOR_TICKERS])

    sector_changes = [float(q.get("change_percent", 0.0)) for q in sector_quotes.values() if q]
    breadth = (
        sum(1 for c in sector_changes if c > 0) / len(sector_changes)
        if sector_changes
        else 0.5
    )
    spx_change = float((sp or {}).get("change_percent", 0.0))
    sentiment_score = max(-1.0, min(1.0, (spx_change / 2.0) * 0.5 + (breadth - 0.5) * 1.0))

    if sentiment_score > 0.25:
        phase, headline = "Expansive", "Risk-on bias persists across major sectors."
    elif sentiment_score < -0.25:
        phase, headline = "Contraction", "Defensive rotation visible in this session."
    else:
        phase, headline = "Range-bound", "Mixed signals — markets in consolidation."

    avg_sector = (statistics.mean(sector_changes) if sector_changes else 0.0)
    body = (
        f"S&P 500 moved {spx_change:+.2f}% with {int(breadth * 100)}% of tracked sectors "
        f"showing positive flow (avg sector change {avg_sector:+.2f}%). The Precision Core engine "
        f"reads this as a {phase.lower()} regime with sentiment score {sentiment_score:+.2f}."
    )

    confidence = 50.0 + min(40.0, abs(sentiment_score) * 80.0)

    response = IntelligenceSummaryResponse(
        phase=phase,
        confidence_pct=round(confidence, 1),
        sentiment_score=round(sentiment_score, 3),
        headline=headline,
        body=body,
        last_updated=datetime.now(timezone.utc).isoformat(),
    )
    await _safe_cache_set(cache_key, response.dict(), ttl=300)
    return response
