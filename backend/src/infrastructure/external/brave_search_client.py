"""Brave Search client — long-tail content (blogs, forums) the structured
news API misses. Used opportunistically; free tier limit is 1 req/sec, 2000/month.
"""
from __future__ import annotations

import asyncio
import hashlib
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

import aiohttp

from src.config import settings

logger = logging.getLogger(__name__)


def _hash_url(url: str) -> str:
    return hashlib.sha1(url.encode("utf-8")).hexdigest()


def _host_of(url: str) -> str:
    try:
        return urlparse(url).netloc or "brave"
    except Exception:
        return "brave"


class BraveSearchClient:
    """Wraps Brave Search Web API.

    Docs: https://api.search.brave.com/app/documentation
    """

    provider_name = "brave"
    NEWS_URL = "https://api.search.brave.com/res/v1/news/search"
    WEB_URL = "https://api.search.brave.com/res/v1/web/search"

    def __init__(self, api_key: Optional[str] = None, timeout: int = 15):
        self._api_key = api_key or settings.BRAVE_API_KEY
        self._timeout = timeout

    def _headers(self) -> Dict[str, str]:
        return {
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
            "X-Subscription-Token": self._api_key or "",
        }

    @staticmethod
    def _parse_age(age: Optional[str], fallback: datetime) -> datetime:
        """Brave returns 'page_age' as ISO8601; fall back to now() if missing."""
        if not age:
            return fallback
        try:
            return datetime.fromisoformat(age.replace("Z", "+00:00"))
        except Exception:
            return fallback

    async def search_news(
        self,
        query: str,
        count: int = 10,
        freshness: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        if not self._api_key:
            logger.warning("BRAVE_API_KEY not set — skipping Brave search")
            return []

        params = {
            "q": query,
            "count": min(count, 20),
            "freshness": freshness or settings.BRAVE_NEWS_FRESHNESS,
            "safesearch": "moderate",
        }
        try:
            await asyncio.sleep(settings.BRAVE_RATE_LIMIT_SEC)
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    self.NEWS_URL,
                    params=params,
                    headers=self._headers(),
                    timeout=self._timeout,
                ) as resp:
                    if resp.status == 429:
                        logger.warning("Brave search rate-limited (429)")
                        return []
                    if resp.status != 200:
                        body = await resp.text()
                        logger.warning(f"Brave news search returned {resp.status}: {body[:200]}")
                        return []
                    payload = await resp.json()
        except Exception as e:
            logger.error(f"Brave news search error for query={query!r}: {e}")
            return []

        now = datetime.now(timezone.utc)
        results = payload.get("results") or []
        articles = []
        for item in results[:count]:
            url = item.get("url") or ""
            if not url:
                continue
            articles.append(
                {
                    "external_id": _hash_url(url),
                    "title": item.get("title") or "",
                    "url": url,
                    "source": (item.get("meta_url") or {}).get("hostname") or _host_of(url),
                    "published_at": self._parse_age(item.get("age") or item.get("page_age"), now),
                    "summary": item.get("description"),
                    "sentiment_score": None,
                    "relevance_score": None,
                    "raw_provider": self.provider_name,
                }
            )
        return articles

    async def search_web(self, query: str, count: int = 10) -> List[Dict[str, Any]]:
        if not self._api_key:
            return []
        params = {"q": query, "count": min(count, 20)}
        try:
            await asyncio.sleep(settings.BRAVE_RATE_LIMIT_SEC)
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    self.WEB_URL,
                    params=params,
                    headers=self._headers(),
                    timeout=self._timeout,
                ) as resp:
                    if resp.status != 200:
                        body = await resp.text()
                        logger.warning(f"Brave web search returned {resp.status}: {body[:200]}")
                        return []
                    payload = await resp.json()
        except Exception as e:
            logger.error(f"Brave web search error for query={query!r}: {e}")
            return []

        now = datetime.now(timezone.utc)
        web = ((payload.get("web") or {}).get("results")) or []
        articles = []
        for item in web[:count]:
            url = item.get("url") or ""
            if not url:
                continue
            articles.append(
                {
                    "external_id": _hash_url(url),
                    "title": item.get("title") or "",
                    "url": url,
                    "source": (item.get("meta_url") or {}).get("hostname") or _host_of(url),
                    "published_at": self._parse_age(item.get("age") or item.get("page_age"), now),
                    "summary": item.get("description"),
                    "sentiment_score": None,
                    "relevance_score": None,
                    "raw_provider": self.provider_name,
                }
            )
        return articles


def brave_client_factory() -> Optional[BraveSearchClient]:
    """Return a Brave client when both the flag and the API key are present."""
    if not settings.BRAVE_SEARCH_ENABLED:
        return None
    if not settings.BRAVE_API_KEY:
        return None
    return BraveSearchClient()
