"""External news provider clients — Marketaux (primary) and Finnhub (fallback)."""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Protocol, runtime_checkable

import aiohttp

from src.config import settings

logger = logging.getLogger(__name__)


@runtime_checkable
class IStockNewsClient(Protocol):
    """Protocol every news provider client implements."""

    provider_name: str

    async def fetch_for_symbol(self, symbol: str, limit: int = 10) -> List[Dict[str, Any]]:
        ...


def _parse_iso(ts: Optional[str]) -> datetime:
    if not ts:
        return datetime.now(timezone.utc)
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        try:
            return datetime.strptime(ts, "%Y-%m-%dT%H:%M:%S.%f%z")
        except Exception:
            return datetime.now(timezone.utc)


class MarketauxClient:
    """Marketaux client — https://www.marketaux.com/documentation"""

    provider_name = "marketaux"
    BASE_URL = "https://api.marketaux.com/v1/news/all"

    def __init__(self, api_key: Optional[str] = None, timeout: int = 15):
        self._api_key = api_key or settings.MARKETAUX_API_KEY
        self._timeout = timeout

    async def fetch_for_symbol(self, symbol: str, limit: int = 10) -> List[Dict[str, Any]]:
        if not self._api_key:
            logger.warning("MARKETAUX_API_KEY not set — skipping fetch")
            return []

        params = {
            "api_token": self._api_key,
            "symbols": symbol.upper(),
            "language": "en",
            "limit": min(limit, 100),
            "filter_entities": "true",
        }
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(self.BASE_URL, params=params, timeout=self._timeout) as resp:
                    if resp.status != 200:
                        body = await resp.text()
                        logger.warning(f"Marketaux returned {resp.status}: {body[:200]}")
                        return []
                    payload = await resp.json()
        except Exception as e:
            logger.error(f"Marketaux fetch error for {symbol}: {e}")
            return []

        articles = []
        for item in payload.get("data", []) or []:
            entity_score = None
            for ent in item.get("entities", []) or []:
                if (ent.get("symbol") or "").upper() == symbol.upper():
                    entity_score = ent.get("sentiment_score")
                    break
            articles.append(
                {
                    "external_id": item.get("uuid") or item.get("url"),
                    "title": item.get("title") or "",
                    "url": item.get("url") or "",
                    "source": item.get("source") or "marketaux",
                    "published_at": _parse_iso(item.get("published_at")),
                    "summary": item.get("description"),
                    "sentiment_score": entity_score,
                    "relevance_score": None,
                    "raw_provider": self.provider_name,
                }
            )
        return articles


class FinnhubClient:
    """Finnhub company news — fallback when Marketaux is disabled or rate-limited."""

    provider_name = "finnhub"
    BASE_URL = "https://finnhub.io/api/v1/company-news"

    def __init__(self, api_key: Optional[str] = None, timeout: int = 15):
        self._api_key = api_key or settings.FINNHUB_API_KEY
        self._timeout = timeout

    async def fetch_for_symbol(self, symbol: str, limit: int = 10) -> List[Dict[str, Any]]:
        if not self._api_key:
            logger.warning("FINNHUB_API_KEY not set — skipping fetch")
            return []

        # Finnhub requires a date range; query past 7 days to keep results tight.
        from datetime import date, timedelta

        to_date = date.today()
        from_date = to_date - timedelta(days=7)
        params = {
            "symbol": symbol.upper(),
            "from": from_date.isoformat(),
            "to": to_date.isoformat(),
            "token": self._api_key,
        }
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(self.BASE_URL, params=params, timeout=self._timeout) as resp:
                    if resp.status != 200:
                        body = await resp.text()
                        logger.warning(f"Finnhub returned {resp.status}: {body[:200]}")
                        return []
                    payload = await resp.json()
        except Exception as e:
            logger.error(f"Finnhub fetch error for {symbol}: {e}")
            return []

        articles = []
        for item in (payload or [])[:limit]:
            ts = item.get("datetime")
            published = (
                datetime.fromtimestamp(ts, tz=timezone.utc) if ts else datetime.now(timezone.utc)
            )
            articles.append(
                {
                    "external_id": str(item.get("id") or item.get("url")),
                    "title": item.get("headline") or "",
                    "url": item.get("url") or "",
                    "source": item.get("source") or "finnhub",
                    "published_at": published,
                    "summary": item.get("summary"),
                    "sentiment_score": None,
                    "relevance_score": None,
                    "raw_provider": self.provider_name,
                }
            )
        return articles


def news_client_factory() -> Optional[IStockNewsClient]:
    """Return the configured news client, or None if disabled / unkeyed."""
    provider = (settings.NEWS_PROVIDER or "").lower()
    if provider == "disabled":
        return None
    if provider == "finnhub":
        if not settings.FINNHUB_API_KEY:
            logger.info("NEWS_PROVIDER=finnhub but FINNHUB_API_KEY missing — news disabled")
            return None
        return FinnhubClient()
    # default: marketaux
    if not settings.MARKETAUX_API_KEY:
        logger.info("NEWS_PROVIDER=marketaux but MARKETAUX_API_KEY missing — news disabled")
        return None
    return MarketauxClient()
