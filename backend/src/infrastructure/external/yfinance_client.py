"""yfinance-backed `IStockDataClient` implementation.

Wraps the synchronous `yfinance` package via `asyncio.to_thread` so the rest of
the codebase can stay async. yfinance handles Yahoo's crumb/cookie auth, retry,
and response shape changes internally — this is the more maintainable choice
for any environment that depends on Yahoo Finance.
"""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

import yfinance as yf

from src.domain.repositories.stock_data_client import IStockDataClient

logger = logging.getLogger(__name__)


class YFinanceClient(IStockDataClient):
    """Async facade over the `yfinance` package."""

    async def search_stocks(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        def _search() -> List[Dict[str, Any]]:
            try:
                result = yf.Search(query, max_results=limit, news_count=0)
            except Exception as e:
                logger.warning(f"yfinance search failed for '{query}': {e}")
                return []
            quotes = getattr(result, "quotes", None) or []
            out: List[Dict[str, Any]] = []
            for q in quotes[:limit]:
                symbol = q.get("symbol", "")
                quote_type = (q.get("quoteType", "") or "").upper()
                if not symbol or quote_type not in ("EQUITY", ""):
                    continue
                if any(c in symbol for c in ("=", "^")):
                    continue
                out.append(
                    {
                        "symbol": symbol,
                        "name": q.get("longname") or q.get("shortname", ""),
                        "exchange": q.get("exchDisp") or q.get("exchange", ""),
                        "sector": q.get("sector", ""),
                        "industry": q.get("industry", ""),
                    }
                )
            return out

        return await asyncio.to_thread(_search)

    async def get_stock_info(self, symbol: str) -> Optional[Dict[str, Any]]:
        def _info() -> Optional[Dict[str, Any]]:
            try:
                t = yf.Ticker(symbol.upper())
                info = t.info or {}
            except Exception as e:
                logger.warning(f"yfinance info failed for {symbol}: {e}")
                return None
            if not info:
                return None
            return {
                "symbol": info.get("symbol", symbol.upper()),
                "name": info.get("longName") or info.get("shortName", ""),
                "exchange": info.get("exchange", ""),
                "sector": info.get("sector"),
                "industry": info.get("industry"),
                "market_cap": info.get("marketCap"),
                "pe_ratio": info.get("trailingPE"),
                "dividend_yield": info.get("dividendYield"),
            }

        return await asyncio.to_thread(_info)

    async def get_current_price(self, symbol: str) -> Optional[Dict[str, Any]]:
        def _price() -> Optional[Dict[str, Any]]:
            try:
                t = yf.Ticker(symbol.upper())
                # fast_info: fastest path, no full info parse
                fi = t.fast_info
                price = (
                    fi.get("last_price")
                    if isinstance(fi, dict)
                    else getattr(fi, "last_price", None)
                )
                if price is None:
                    # Fallback to history
                    hist = t.history(period="5d", interval="1d")
                    if hist is None or hist.empty:
                        return None
                    row = hist.iloc[-1]
                    return {
                        "price": float(row["Close"]),
                        "volume": int(row.get("Volume", 0) or 0),
                        "timestamp": datetime.utcnow(),
                        "open": float(row.get("Open", row["Close"])),
                        "high": float(row.get("High", row["Close"])),
                        "low": float(row.get("Low", row["Close"])),
                        "close": float(row["Close"]),
                    }

                def _g(name):
                    if isinstance(fi, dict):
                        return fi.get(name)
                    return getattr(fi, name, None)

                prev = _g("previous_close") or price
                return {
                    "price": float(price),
                    "volume": int(_g("last_volume") or 0),
                    "timestamp": datetime.utcnow(),
                    "open": float(_g("open") or price),
                    "high": float(_g("day_high") or price),
                    "low": float(_g("day_low") or price),
                    "close": float(price),
                    "previous_close": float(prev),
                    "change": float(price) - float(prev),
                    "change_percent": ((float(price) - float(prev)) / float(prev) * 100)
                    if prev
                    else 0.0,
                }
            except Exception as e:
                logger.warning(f"yfinance price failed for {symbol}: {e}")
                return None

        return await asyncio.to_thread(_price)

    async def get_historical_data(
        self,
        symbol: str,
        period: str = "1mo",
        interval: str = "1d",
    ) -> Optional[List[Dict[str, Any]]]:
        def _hist() -> Optional[List[Dict[str, Any]]]:
            try:
                t = yf.Ticker(symbol.upper())
                df = t.history(period=period, interval=interval, auto_adjust=False)
            except Exception as e:
                logger.warning(f"yfinance history failed for {symbol}: {e}")
                return None
            if df is None or df.empty:
                return None
            out: List[Dict[str, Any]] = []
            for ts, row in df.iterrows():
                close = row.get("Close")
                if close is None or (isinstance(close, float) and close != close):  # NaN
                    continue
                ts_py = ts.to_pydatetime() if hasattr(ts, "to_pydatetime") else ts
                out.append(
                    {
                        "timestamp": ts_py,
                        "price": float(close),
                        "open": float(row.get("Open", close)),
                        "high": float(row.get("High", close)),
                        "low": float(row.get("Low", close)),
                        "close": float(close),
                        "volume": int(row.get("Volume", 0) or 0),
                    }
                )
            logger.info(f"Got {len(out)} historical records for {symbol}")
            return out or None

        return await asyncio.to_thread(_hist)

    async def get_quote(self, symbol: str) -> Optional[Dict[str, Any]]:
        def _quote() -> Optional[Dict[str, Any]]:
            try:
                t = yf.Ticker(symbol.upper())
                info = t.info or {}
            except Exception as e:
                logger.warning(f"yfinance quote failed for {symbol}: {e}")
                return None
            if not info:
                return None
            price = info.get("regularMarketPrice") or info.get("currentPrice")
            return {
                "symbol": info.get("symbol", symbol.upper()),
                "name": info.get("longName") or info.get("shortName", ""),
                "price": price,
                "previous_close": info.get("regularMarketPreviousClose")
                or info.get("previousClose"),
                "open": info.get("regularMarketOpen") or info.get("open"),
                "day_high": info.get("regularMarketDayHigh") or info.get("dayHigh"),
                "day_low": info.get("regularMarketDayLow") or info.get("dayLow"),
                "volume": info.get("regularMarketVolume") or info.get("volume"),
                "market_cap": info.get("marketCap"),
                "pe_ratio": info.get("trailingPE"),
                "eps": info.get("trailingEps"),
                "dividend_yield": info.get("dividendYield"),
                "fifty_two_week_high": info.get("fiftyTwoWeekHigh"),
                "fifty_two_week_low": info.get("fiftyTwoWeekLow"),
                "average_volume": info.get("averageVolume"),
                "exchange": info.get("exchange", ""),
                "currency": info.get("currency", "USD"),
                "change": info.get("regularMarketChange"),
                "change_percent": info.get("regularMarketChangePercent"),
            }

        return await asyncio.to_thread(_quote)

    async def get_multiple_quotes(self, symbols: List[str]) -> Dict[str, Dict[str, Any]]:
        if not symbols:
            return {}

        def _batch() -> Dict[str, Dict[str, Any]]:
            try:
                tickers = yf.Tickers(" ".join(s.upper() for s in symbols))
            except Exception as e:
                logger.warning(f"yfinance batch failed: {e}")
                return {}
            out: Dict[str, Dict[str, Any]] = {}
            for sym in symbols:
                key = sym.upper()
                try:
                    fi = tickers.tickers[key].fast_info
                    price = (
                        fi.get("last_price")
                        if isinstance(fi, dict)
                        else getattr(fi, "last_price", None)
                    )
                    if price is None:
                        continue
                    prev = (
                        fi.get("previous_close")
                        if isinstance(fi, dict)
                        else getattr(fi, "previous_close", None)
                    ) or price
                    out[key] = {
                        "price": float(price),
                        "change": float(price) - float(prev),
                        "change_percent": ((float(price) - float(prev)) / float(prev) * 100)
                        if prev
                        else 0.0,
                        "volume": int(
                            (
                                fi.get("last_volume")
                                if isinstance(fi, dict)
                                else getattr(fi, "last_volume", 0)
                            )
                            or 0
                        ),
                    }
                except Exception as e:
                    logger.debug(f"yfinance per-symbol miss for {key}: {e}")
            return out

        return await asyncio.to_thread(_batch)
