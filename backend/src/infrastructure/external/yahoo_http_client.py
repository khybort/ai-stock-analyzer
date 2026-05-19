"""Yahoo Finance — direct HTTP implementation with manual crumb auth.

One of two `IStockDataClient` implementations. Native asyncio, no thread
offload. For most cases prefer `YFinanceClient` (more robust against Yahoo's
periodic API changes).
"""
import asyncio
import logging
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any, Dict, List, Optional

import aiohttp

from src.domain.entities.stock import Stock, StockPrice
from src.domain.repositories.stock_data_client import IStockDataClient

logger = logging.getLogger(__name__)


class YahooHTTPClient(IStockDataClient):
    """Direct-HTTP Yahoo Finance client (aiohttp + crumb/cookie auth)."""

    # Multiple User-Agent strings to rotate
    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    ]

    # API Endpoints
    SEARCH_URL = "https://query1.finance.yahoo.com/v1/finance/search"
    CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart"
    QUOTE_URL = "https://query1.finance.yahoo.com/v7/finance/quote"

    # Auth flow endpoints — needed to obtain `crumb` for /v7/finance/quote.
    # Yahoo started enforcing this around 2024-05: requests without crumb+cookie
    # return HTTP 401. See https://github.com/ranaroussi/yfinance for reference.
    CONSENT_URL = "https://fc.yahoo.com"
    CRUMB_URL = "https://query2.finance.yahoo.com/v1/test/getcrumb"

    # Class-level shared auth state so a single warm-up is amortized across
    # every YahooFinanceClient instance (FastAPI creates one per request).
    _shared_cookie_jar: Optional[aiohttp.CookieJar] = None
    _shared_crumb: Optional[str] = None
    _auth_lock: Optional[asyncio.Lock] = None

    def __init__(self):
        self._cache_ttl = 60
        self._max_retries = 3
        self._retry_delay = 2
        self._rate_limit_delay = 1  # Delay between requests to avoid rate limiting
        self._last_request_time = {}  # Track last request time per endpoint
        self._request_count = {}  # Track request count per minute
        self._rate_limit_window = 60  # 1 minute window

    def _get_headers(self) -> dict:
        return {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json,text/html,*/*",
            "Accept-Language": "en-US,en;q=0.9",
        }

    @classmethod
    def _get_auth_lock(cls) -> asyncio.Lock:
        if cls._auth_lock is None:
            cls._auth_lock = asyncio.Lock()
        return cls._auth_lock

    async def _ensure_crumb(self, force_refresh: bool = False) -> Optional[str]:
        """Fetch and cache the Yahoo Finance auth crumb.

        Two-step flow:
          1. GET fc.yahoo.com — sets consent cookies (A1, A3, A1S, GUC).
          2. GET /v1/test/getcrumb with those cookies — returns crumb string.

        Returns the crumb or None if the flow failed (we'll still try the
        request crumb-less; some endpoints like v8/chart work without it).
        """
        cls = type(self)
        if cls._shared_crumb and not force_refresh:
            return cls._shared_crumb

        async with self._get_auth_lock():
            if cls._shared_crumb and not force_refresh:
                return cls._shared_crumb

            if cls._shared_cookie_jar is None or force_refresh:
                cls._shared_cookie_jar = aiohttp.CookieJar(unsafe=True)

            timeout = aiohttp.ClientTimeout(total=10)
            try:
                async with aiohttp.ClientSession(
                    headers=self._get_headers(),
                    cookie_jar=cls._shared_cookie_jar,
                    timeout=timeout,
                ) as session:
                    # 1) consent cookies
                    try:
                        async with session.get(self.CONSENT_URL, allow_redirects=True) as resp:
                            await resp.read()
                    except Exception as e:
                        logger.debug(f"Consent step warning: {e}")
                    # 2) crumb
                    async with session.get(self.CRUMB_URL) as resp:
                        if resp.status == 200:
                            crumb = (await resp.text()).strip()
                            if crumb and len(crumb) < 64 and "<" not in crumb:
                                cls._shared_crumb = crumb
                                logger.info("Yahoo Finance crumb obtained")
                                return crumb
                        logger.warning(f"Crumb fetch failed: HTTP {resp.status}")
            except Exception as e:
                logger.warning(f"Crumb fetch error: {e}")

        return None

    def _needs_crumb(self, url: str) -> bool:
        """v7/quote endpoint requires crumb+cookie since 2024."""
        return "/v7/finance/quote" in url

    async def _http_get(self, url: str, params: dict = None) -> Optional[dict]:
        """Make HTTP GET request with retry logic, rate limiting, and crumb auth."""
        endpoint = url.split("/")[-1]
        current_time = datetime.utcnow().timestamp()

        # Rate limiting: check if we've made too many requests
        if endpoint in self._last_request_time:
            time_since_last = current_time - self._last_request_time[endpoint]
            if time_since_last < self._rate_limit_delay:
                await asyncio.sleep(self._rate_limit_delay - time_since_last)

        # Track request count
        if endpoint not in self._request_count:
            self._request_count[endpoint] = []

        # Clean old requests (older than 1 minute)
        self._request_count[endpoint] = [
            t for t in self._request_count[endpoint] if current_time - t < self._rate_limit_window
        ]

        # Check if we're hitting rate limits (max 60 requests per minute per endpoint)
        if len(self._request_count[endpoint]) >= 50:
            wait_time = self._rate_limit_window - (current_time - self._request_count[endpoint][0])
            if wait_time > 0:
                logger.info(f"Rate limit approaching for {endpoint}, waiting {wait_time:.1f}s")
                await asyncio.sleep(wait_time)

        cls = type(self)
        request_params = dict(params or {})

        # Inject crumb on endpoints that need it. _ensure_crumb seeds the shared
        # cookie jar even when called from a session that doesn't need crumb.
        if self._needs_crumb(url):
            crumb = await self._ensure_crumb()
            if crumb:
                request_params["crumb"] = crumb

        if cls._shared_cookie_jar is None:
            cls._shared_cookie_jar = aiohttp.CookieJar(unsafe=True)

        for attempt in range(self._max_retries):
            try:
                timeout = aiohttp.ClientTimeout(total=15)
                async with aiohttp.ClientSession(
                    headers=self._get_headers(),
                    cookie_jar=cls._shared_cookie_jar,
                ) as session:
                    async with session.get(url, params=request_params, timeout=timeout) as response:
                        # Track successful request
                        self._last_request_time[endpoint] = datetime.utcnow().timestamp()
                        self._request_count[endpoint].append(current_time)

                        if response.status == 200:
                            return await response.json()
                        elif response.status == 401 and self._needs_crumb(url):
                            # Stale crumb — refresh and retry once.
                            logger.info(f"401 for {endpoint}, refreshing crumb")
                            new_crumb = await self._ensure_crumb(force_refresh=True)
                            if new_crumb:
                                request_params["crumb"] = new_crumb
                            continue
                        elif response.status == 429:
                            # Rate limited - wait longer before retry
                            wait_time = self._retry_delay * (attempt + 2)
                            logger.warning(f"Rate limited on {endpoint}, waiting {wait_time}s")
                            await asyncio.sleep(wait_time)
                            continue
                        elif response.status == 404:
                            # Not found - don't retry
                            logger.debug(f"404 for {url}")
                            return None
                        else:
                            logger.warning(f"HTTP {response.status} for {url}")
            except asyncio.TimeoutError:
                logger.warning(f"Timeout on attempt {attempt + 1} for {endpoint}")
            except aiohttp.ClientError as e:
                logger.warning(f"Client error on attempt {attempt + 1} for {endpoint}: {e}")
            except Exception as e:
                logger.warning(f"Error on attempt {attempt + 1} for {endpoint}: {e}")

            if attempt < self._max_retries - 1:
                await asyncio.sleep(self._retry_delay * (attempt + 1))

        return None

    async def search_stocks(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Search stocks using Yahoo Finance autocomplete API"""
        params = {
            "q": query,
            "quotesCount": limit,
            "newsCount": 0,
            "enableFuzzyQuery": "false",
        }

        data = await self._http_get(self.SEARCH_URL, params)

        if not data:
            # Fallback: try to get info for exact symbol via chart API
            logger.info(f"Search API unavailable, trying chart API for {query}")
            chart_info = await self._get_stock_info_from_chart(query.upper())
            if chart_info:
                return [chart_info]
            return []

        quotes = data.get("quotes", [])
        results = []

        for quote in quotes[:limit]:
            symbol = quote.get("symbol", "")
            quote_type = quote.get("quoteType", "").upper()

            # Filter: only stocks (EQUITY), exclude options/futures
            if (
                symbol
                and quote_type in ["EQUITY", ""]
                and len(symbol) <= 10
                and not any(c in symbol for c in ["=", "^"])
                and symbol.replace("-", "").replace(".", "").isalnum()
            ):
                results.append(
                    {
                        "symbol": symbol,
                        "name": quote.get("longname") or quote.get("shortname", ""),
                        "exchange": quote.get("exchDisp") or quote.get("exchange", ""),
                        "sector": quote.get("sector", ""),
                        "industry": quote.get("industry", ""),
                    }
                )

        logger.info(f"Search '{query}' returned {len(results)} results")
        return results

    async def _get_stock_info_from_chart(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Get basic stock info from chart API (fallback)"""
        url = f"{self.CHART_URL}/{symbol}"
        params = {"interval": "1d", "range": "1d"}

        data = await self._http_get(url, params)
        if data:
            result = data.get("chart", {}).get("result", [])
            if result:
                meta = result[0].get("meta", {})
                return {
                    "symbol": meta.get("symbol", symbol),
                    "name": meta.get("longName") or meta.get("shortName", symbol),
                    "exchange": meta.get("exchangeName", ""),
                    "sector": "",
                    "industry": "",
                }
        return None

    async def get_stock_info(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Get stock information via HTTP API (Chart API primary for reliability)"""
        # Try chart API first (more reliable)
        chart_info = await self._get_stock_info_from_chart(symbol)
        if chart_info:
            return chart_info

        # Fallback: quote endpoint
        params = {"symbols": symbol.upper()}
        data = await self._http_get(self.QUOTE_URL, params)

        if data:
            result = data.get("quoteResponse", {}).get("result", [])
            if result:
                quote = result[0]
                return {
                    "symbol": quote.get("symbol", symbol.upper()),
                    "name": quote.get("longName") or quote.get("shortName", ""),
                    "exchange": quote.get("exchange", ""),
                    "sector": quote.get("sector"),
                    "industry": quote.get("industry"),
                    "market_cap": quote.get("marketCap"),
                    "pe_ratio": quote.get("trailingPE"),
                }

        logger.warning(f"Could not get info for {symbol}")
        return None

    async def get_current_price(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Get current stock price via HTTP API (Chart API primary for reliability)"""
        # Method 1: Chart API (more reliable, less rate limiting)
        price_data = await self._get_price_from_chart(symbol)
        if price_data:
            return price_data

        # Method 2: Quote API (fallback)
        params = {"symbols": symbol.upper()}
        data = await self._http_get(self.QUOTE_URL, params)

        if data:
            result = data.get("quoteResponse", {}).get("result", [])
            if result:
                quote = result[0]
                price = quote.get("regularMarketPrice")
                if price:
                    return {
                        "price": float(price),
                        "volume": int(quote.get("regularMarketVolume", 0)),
                        "timestamp": datetime.utcnow(),
                        "open": float(quote.get("regularMarketOpen", price)),
                        "high": float(quote.get("regularMarketDayHigh", price)),
                        "low": float(quote.get("regularMarketDayLow", price)),
                        "close": float(price),
                        "previous_close": float(quote.get("regularMarketPreviousClose", price)),
                        "change": float(quote.get("regularMarketChange", 0)),
                        "change_percent": float(quote.get("regularMarketChangePercent", 0)),
                    }

        logger.warning(f"Could not get price for {symbol}")
        return None

    async def _get_price_from_chart(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Get price from chart API"""
        url = f"{self.CHART_URL}/{symbol.upper()}"
        params = {"interval": "1d", "range": "5d"}

        data = await self._http_get(url, params)

        if data:
            result = data.get("chart", {}).get("result", [])
            if result:
                meta = result[0].get("meta", {})
                quote = result[0].get("indicators", {}).get("quote", [{}])[0]

                close_prices = quote.get("close", [])

                # Find last valid price
                for i in range(len(close_prices) - 1, -1, -1):
                    if close_prices[i] is not None:
                        open_prices = quote.get("open", [])
                        high_prices = quote.get("high", [])
                        low_prices = quote.get("low", [])
                        volumes = quote.get("volume", [])

                        return {
                            "price": float(close_prices[i]),
                            "volume": int(volumes[i]) if i < len(volumes) and volumes[i] else 0,
                            "timestamp": datetime.utcnow(),
                            "open": float(open_prices[i])
                            if i < len(open_prices) and open_prices[i]
                            else float(close_prices[i]),
                            "high": float(high_prices[i])
                            if i < len(high_prices) and high_prices[i]
                            else float(close_prices[i]),
                            "low": float(low_prices[i])
                            if i < len(low_prices) and low_prices[i]
                            else float(close_prices[i]),
                            "close": float(close_prices[i]),
                        }

        logger.warning(f"Could not get price for {symbol}")
        return None

    async def get_historical_data(
        self,
        symbol: str,
        period: str = "1mo",
        interval: str = "1d",
    ) -> Optional[List[Dict[str, Any]]]:
        """Get historical stock data via HTTP API"""
        url = f"{self.CHART_URL}/{symbol.upper()}"
        params = {"interval": interval, "range": period}

        data = await self._http_get(url, params)

        if not data:
            logger.warning(f"No historical data for {symbol}")
            return None

        result = data.get("chart", {}).get("result", [])
        if not result:
            return None

        timestamps = result[0].get("timestamp", [])
        quote = result[0].get("indicators", {}).get("quote", [{}])[0]

        if not timestamps:
            return None

        close_prices = quote.get("close", [])
        open_prices = quote.get("open", [])
        high_prices = quote.get("high", [])
        low_prices = quote.get("low", [])
        volumes = quote.get("volume", [])

        historical = []
        for i, ts in enumerate(timestamps):
            if i < len(close_prices) and close_prices[i] is not None:
                historical.append(
                    {
                        "timestamp": datetime.fromtimestamp(ts),
                        "price": float(close_prices[i]),
                        "open": float(open_prices[i])
                        if i < len(open_prices) and open_prices[i]
                        else float(close_prices[i]),
                        "high": float(high_prices[i])
                        if i < len(high_prices) and high_prices[i]
                        else float(close_prices[i]),
                        "low": float(low_prices[i])
                        if i < len(low_prices) and low_prices[i]
                        else float(close_prices[i]),
                        "close": float(close_prices[i]),
                        "volume": int(volumes[i]) if i < len(volumes) and volumes[i] else 0,
                    }
                )

        logger.info(f"Got {len(historical)} historical records for {symbol}")
        return historical if historical else None

    async def get_quote(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Get comprehensive quote data"""
        params = {"symbols": symbol.upper()}
        data = await self._http_get(self.QUOTE_URL, params)

        if data:
            result = data.get("quoteResponse", {}).get("result", [])
            if result:
                q = result[0]
                return {
                    "symbol": q.get("symbol", symbol.upper()),
                    "name": q.get("longName") or q.get("shortName", ""),
                    "price": q.get("regularMarketPrice"),
                    "previous_close": q.get("regularMarketPreviousClose"),
                    "open": q.get("regularMarketOpen"),
                    "day_high": q.get("regularMarketDayHigh"),
                    "day_low": q.get("regularMarketDayLow"),
                    "volume": q.get("regularMarketVolume"),
                    "market_cap": q.get("marketCap"),
                    "pe_ratio": q.get("trailingPE"),
                    "eps": q.get("trailingEps"),
                    "dividend_yield": q.get("dividendYield"),
                    "fifty_two_week_high": q.get("fiftyTwoWeekHigh"),
                    "fifty_two_week_low": q.get("fiftyTwoWeekLow"),
                    "average_volume": q.get("averageVolume"),
                    "exchange": q.get("exchange", ""),
                    "currency": q.get("currency", "USD"),
                    "change": q.get("regularMarketChange"),
                    "change_percent": q.get("regularMarketChangePercent"),
                }

        return None

    async def get_multiple_quotes(self, symbols: List[str]) -> Dict[str, Dict[str, Any]]:
        """Get quotes for multiple symbols in one request"""
        params = {"symbols": ",".join(s.upper() for s in symbols)}
        data = await self._http_get(self.QUOTE_URL, params)

        result = {}
        if data:
            quotes = data.get("quoteResponse", {}).get("result", [])
            for q in quotes:
                symbol = q.get("symbol")
                if symbol:
                    result[symbol] = {
                        "price": q.get("regularMarketPrice"),
                        "change": q.get("regularMarketChange"),
                        "change_percent": q.get("regularMarketChangePercent"),
                        "volume": q.get("regularMarketVolume"),
                    }

        return result

    # to_stock_entity / to_stock_price_entity inherited from IStockDataClient
