"""
Dynamic Portfolio Data Fetcher
All data fetched in real-time from SEC EDGAR, Yahoo Finance, and ETF APIs
NO hardcoded or mock data - everything is live
"""
import asyncio
import logging
import re
import xml.etree.ElementTree as ET
from datetime import datetime
from typing import Any, Dict, List, Optional

import aiohttp

logger = logging.getLogger(__name__)


class SECEdgarClient:
    """
    SEC EDGAR API Client for 13F Holdings
    Fetches real institutional investor holdings from SEC filings
    """

    BASE_URL = "https://data.sec.gov"
    SEARCH_URL = "https://efts.sec.gov/LATEST/search-index"

    # SEC requires a user-agent with contact info
    USER_AGENT = "StockAnalyzer/1.0 (contact@example.com)"

    def __init__(self):
        self._rate_limit_delay = 0.1  # SEC requires max 10 requests/second

    def _get_headers(self) -> dict:
        return {
            "User-Agent": self.USER_AGENT,
            "Accept": "application/json",
            "Host": "data.sec.gov",
        }

    async def _fetch(self, url: str) -> Optional[bytes]:
        """Fetch URL with rate limiting"""
        await asyncio.sleep(self._rate_limit_delay)
        try:
            timeout = aiohttp.ClientTimeout(total=30)
            async with aiohttp.ClientSession(headers=self._get_headers()) as session:
                async with session.get(url, timeout=timeout) as response:
                    if response.status == 200:
                        return await response.read()
                    logger.warning(f"SEC API returned {response.status} for {url}")
                    return None
        except Exception as e:
            logger.error(f"SEC fetch error: {e}")
            return None

    async def _fetch_json(self, url: str) -> Optional[dict]:
        """Fetch JSON from SEC"""
        data = await self._fetch(url)
        if data:
            import json

            return json.loads(data)
        return None

    async def search_companies(self, query: str, form_type: str = "13F") -> List[Dict[str, Any]]:
        """
        Search for companies that file 13F reports
        Returns list of companies with their CIK numbers
        Enhanced with multiple search strategies
        """
        try:
            results = []
            query_lower = query.lower().strip()

            if len(query_lower) < 2:
                return []

            # Strategy 1: Search company tickers (most comprehensive)
            tickers_url = f"{self.BASE_URL}/files/company_tickers.json"
            data = await self._fetch_json(tickers_url)

            if data:
                for key, company in data.items():
                    title = company.get("title", "").lower()
                    ticker = company.get("ticker", "").lower()
                    cik_str = str(company.get("cik_str", ""))

                    # Multiple matching strategies
                    if (
                        query_lower in title
                        or query_lower in ticker
                        or query_lower in cik_str
                        or any(word in title for word in query_lower.split() if len(word) > 2)
                    ):
                        results.append(
                            {
                                "cik": cik_str,
                                "ticker": company.get("ticker", ""),
                                "name": company.get("title", ""),
                            }
                        )

            # Strategy 2: Search company names (alternative endpoint)
            try:
                # Try SEC company names endpoint
                names_url = f"{self.BASE_URL}/files/company_tickers_exchange.json"
                names_data = await self._fetch_json(names_url)

                if names_data:
                    for company in names_data.values():
                        if isinstance(company, dict):
                            title = company.get("title", "").lower()
                            ticker = company.get("ticker", "").lower()
                            cik_str = str(company.get("cik_str", ""))

                            if (
                                query_lower in title
                                or query_lower in ticker
                                or any(
                                    word in title for word in query_lower.split() if len(word) > 2
                                )
                            ):
                                # Avoid duplicates
                                if not any(r["cik"] == cik_str for r in results):
                                    results.append(
                                        {
                                            "cik": cik_str,
                                            "ticker": company.get("ticker", ""),
                                            "name": company.get("title", ""),
                                        }
                                    )
            except Exception as e:
                logger.debug(f"Alternative search failed: {e}")

            # Remove duplicates and sort by relevance
            seen_ciks = set()
            unique_results = []
            for r in results:
                if r["cik"] not in seen_ciks and r["cik"]:
                    seen_ciks.add(r["cik"])
                    unique_results.append(r)

            # Sort by relevance (exact matches first, then partial)
            def relevance_score(r):
                name_lower = r["name"].lower()
                ticker_lower = (r.get("ticker") or "").lower()
                score = 0
                if query_lower == name_lower or query_lower == ticker_lower:
                    score += 100
                elif name_lower.startswith(query_lower) or ticker_lower.startswith(query_lower):
                    score += 50
                elif query_lower in name_lower or query_lower in ticker_lower:
                    score += 25
                return score

            unique_results.sort(key=relevance_score, reverse=True)

            return unique_results[:50]  # Return more results

        except Exception as e:
            logger.error(f"Company search error: {e}", exc_info=True)
            return []

    async def get_company_filings(self, cik: str) -> Dict[str, Any]:
        """Get all filings for a company"""
        cik_padded = cik.zfill(10)
        url = f"{self.BASE_URL}/submissions/CIK{cik_padded}.json"
        return await self._fetch_json(url) or {}

    async def get_latest_13f_holdings(self, cik: str) -> List[Dict[str, Any]]:
        """
        Fetch the latest 13F-HR holdings for an institutional investor
        Returns parsed holdings with real data
        """
        try:
            # Get company filings
            filings_data = await self.get_company_filings(cik)
            if not filings_data:
                logger.warning(f"No filings found for CIK {cik}")
                return []

            # Find latest 13F-HR filing
            recent = filings_data.get("filings", {}).get("recent", {})
            forms = recent.get("form", [])
            accessions = recent.get("accessionNumber", [])
            dates = recent.get("filingDate", [])

            latest_13f = None
            latest_date = None

            for i, form in enumerate(forms):
                if form in ["13F-HR", "13F-HR/A"]:
                    latest_13f = accessions[i]
                    latest_date = dates[i]
                    break

            if not latest_13f:
                logger.warning(f"No 13F filing found for CIK {cik}")
                return []

            # Fetch the infotable.xml (holdings data)
            cik_padded = cik.zfill(10)
            acc_clean = latest_13f.replace("-", "")

            # Try JSON format first
            info_url = (
                f"{self.BASE_URL}/Archives/edgar/data/{cik_padded}/{acc_clean}/infotable.json"
            )
            holdings_data = await self._fetch_json(info_url)

            if holdings_data:
                return self._parse_13f_json(holdings_data, latest_date)

            # Fallback to XML
            xml_url = f"{self.BASE_URL}/Archives/edgar/data/{cik_padded}/{acc_clean}/infotable.xml"
            xml_data = await self._fetch(xml_url)

            if xml_data:
                return self._parse_13f_xml(xml_data, latest_date)

            return []

        except Exception as e:
            logger.error(f"Error fetching 13F for CIK {cik}: {e}")
            return []

    def _parse_13f_json(self, data: dict, filing_date: str) -> List[Dict[str, Any]]:
        """Parse 13F holdings from JSON format"""
        holdings = []
        info_tables = data.get("infoTable", [])

        if isinstance(info_tables, dict):
            info_tables = [info_tables]

        # Calculate total value for weight calculation
        total_value = sum(
            float(h.get("value", 0)) * 1000  # Values in thousands
            for h in info_tables
            if isinstance(h, dict)
        )

        for holding in info_tables:
            if not isinstance(holding, dict):
                continue

            value = float(holding.get("value", 0)) * 1000
            shares_data = holding.get("shrsOrPrnAmt", {})
            shares = int(shares_data.get("sshPrnamt", 0)) if isinstance(shares_data, dict) else 0

            weight = (value / total_value * 100) if total_value > 0 else 0

            holdings.append(
                {
                    "name": holding.get("nameOfIssuer", "Unknown"),
                    "cusip": holding.get("cusip", ""),
                    "value": value,
                    "shares": shares,
                    "weight_percent": round(weight, 2),
                    "share_type": shares_data.get("sshPrnamtType", "")
                    if isinstance(shares_data, dict)
                    else "",
                    "put_call": holding.get("putCall"),
                    "filing_date": filing_date,
                }
            )

        # Sort by value descending
        holdings.sort(key=lambda x: x["value"], reverse=True)
        return holdings[:25]  # Top 25 holdings

    def _parse_13f_xml(self, xml_data: bytes, filing_date: str) -> List[Dict[str, Any]]:
        """Parse 13F holdings from XML format"""
        try:
            # Remove namespace for easier parsing
            xml_str = xml_data.decode("utf-8")
            xml_str = re.sub(r'xmlns[^"]*"[^"]*"', "", xml_str)

            root = ET.fromstring(xml_str)
            holdings = []
            total_value = 0

            # First pass: calculate total
            for info in root.findall(".//infoTable"):
                value_elem = info.find("value")
                if value_elem is not None and value_elem.text:
                    total_value += float(value_elem.text) * 1000

            # Second pass: extract holdings
            for info in root.findall(".//infoTable"):
                name_elem = info.find("nameOfIssuer")
                cusip_elem = info.find("cusip")
                value_elem = info.find("value")
                shares_elem = info.find(".//sshPrnamt")

                name = name_elem.text if name_elem is not None else "Unknown"
                cusip = cusip_elem.text if cusip_elem is not None else ""
                value = (
                    float(value_elem.text) * 1000
                    if value_elem is not None and value_elem.text
                    else 0
                )
                shares = (
                    int(shares_elem.text) if shares_elem is not None and shares_elem.text else 0
                )

                weight = (value / total_value * 100) if total_value > 0 else 0

                holdings.append(
                    {
                        "name": name,
                        "cusip": cusip,
                        "value": value,
                        "shares": shares,
                        "weight_percent": round(weight, 2),
                        "filing_date": filing_date,
                    }
                )

            holdings.sort(key=lambda x: x["value"], reverse=True)
            return holdings[:25]

        except Exception as e:
            logger.error(f"XML parsing error: {e}")
            return []


class YahooFinanceClient:
    """Yahoo Finance API for real-time prices and ETF holdings"""

    QUOTE_URL = "https://query1.finance.yahoo.com/v7/finance/quote"
    SUMMARY_URL = "https://query1.finance.yahoo.com/v10/finance/quoteSummary"

    USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"

    def _get_headers(self) -> dict:
        return {
            "User-Agent": self.USER_AGENT,
            "Accept": "application/json",
        }

    async def _fetch_json(self, url: str, params: dict = None) -> Optional[dict]:
        try:
            timeout = aiohttp.ClientTimeout(total=15)
            async with aiohttp.ClientSession(headers=self._get_headers()) as session:
                async with session.get(url, params=params, timeout=timeout) as response:
                    if response.status == 200:
                        return await response.json()
                    return None
        except Exception as e:
            logger.error(f"Yahoo fetch error: {e}")
            return None

    async def get_quotes(self, symbols: List[str]) -> Dict[str, Dict[str, Any]]:
        """Get real-time quotes for multiple symbols"""
        if not symbols:
            return {}

        params = {"symbols": ",".join(symbols)}
        data = await self._fetch_json(self.QUOTE_URL, params)

        if not data or "quoteResponse" not in data:
            return {}

        results = {}
        for quote in data["quoteResponse"].get("result", []):
            symbol = quote.get("symbol")
            if symbol:
                results[symbol] = {
                    "symbol": symbol,
                    "name": quote.get("longName") or quote.get("shortName", ""),
                    "price": quote.get("regularMarketPrice"),
                    "change": quote.get("regularMarketChange"),
                    "change_percent": quote.get("regularMarketChangePercent"),
                    "previous_close": quote.get("regularMarketPreviousClose"),
                    "market_cap": quote.get("marketCap"),
                    "sector": quote.get("sector", ""),
                    "industry": quote.get("industry", ""),
                }

        return results

    async def get_etf_holdings(self, symbol: str) -> List[Dict[str, Any]]:
        """Get ETF top holdings from Yahoo Finance"""
        params = {"modules": "topHoldings,fundProfile"}
        url = f"{self.SUMMARY_URL}/{symbol}"

        data = await self._fetch_json(url, params)
        if not data:
            return []

        result = data.get("quoteSummary", {}).get("result", [])
        if not result:
            return []

        top_holdings = result[0].get("topHoldings", {}).get("holdings", [])

        holdings = []
        for h in top_holdings:
            weight_raw = h.get("holdingPercent", {})
            weight = float(weight_raw.get("raw", 0)) * 100 if isinstance(weight_raw, dict) else 0

            holdings.append(
                {
                    "symbol": h.get("symbol", ""),
                    "name": h.get("holdingName", ""),
                    "weight_percent": round(weight, 2),
                }
            )

        return holdings

    async def get_institutional_holders(self, symbol: str) -> List[Dict[str, Any]]:
        """Get top institutional holders for a stock"""
        params = {"modules": "institutionOwnership"}
        url = f"{self.SUMMARY_URL}/{symbol}"

        data = await self._fetch_json(url, params)
        if not data:
            return []

        result = data.get("quoteSummary", {}).get("result", [])
        if not result:
            return []

        ownership = result[0].get("institutionOwnership", {}).get("ownershipList", [])

        holders = []
        for h in ownership[:10]:
            holders.append(
                {
                    "organization": h.get("organization", ""),
                    "shares": h.get("position", {}).get("raw", 0),
                    "value": h.get("value", {}).get("raw", 0),
                    "percent_held": h.get("pctHeld", {}).get("raw", 0) * 100,
                    "report_date": h.get("reportDate", {}).get("fmt", ""),
                }
            )

        return holders


class ETFDataClient:
    """Fetch real ETF holdings from various providers"""

    # ARK Invest API
    ARK_API = "https://arkfunds.io/api/v2/etf/holdings"

    async def get_ark_holdings(self, fund: str = "ARKK") -> List[Dict[str, Any]]:
        """Get ARK ETF holdings from their API"""
        try:
            url = f"{self.ARK_API}?symbol={fund}"

            timeout = aiohttp.ClientTimeout(total=15)
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=timeout) as response:
                    if response.status != 200:
                        return []

                    data = await response.json()

                    holdings = []
                    for h in data.get("holdings", [])[:20]:
                        holdings.append(
                            {
                                "symbol": h.get("ticker", ""),
                                "name": h.get("company", ""),
                                "shares": h.get("shares", 0),
                                "weight_percent": float(h.get("weight", 0)) * 100,
                                "market_value": h.get("market_value", 0),
                            }
                        )

                    return holdings

        except Exception as e:
            logger.error(f"ARK holdings fetch error: {e}")
            return []


class DynamicPortfolioService:
    """
    Fully dynamic portfolio service
    All data fetched in real-time - NO hardcoded values
    """

    def __init__(self):
        self.sec_client = SECEdgarClient()
        self.yahoo_client = YahooFinanceClient()
        self.etf_client = ETFDataClient()
        self._cache = {}
        self._cache_ttl = 1800  # 30 min cache

    async def search_institutional_investors(self, query: str) -> List[Dict[str, Any]]:
        """Search for institutional investors by name"""
        return await self.sec_client.search_companies(query, "13F")

    async def get_investor_portfolio(self, cik: str, investor_name: str = "") -> Dict[str, Any]:
        """
        Get any institutional investor's portfolio by CIK
        100% dynamic - fetches real SEC 13F data
        """
        # Check cache
        cache_key = f"portfolio_{cik}"
        if cache_key in self._cache:
            cached, timestamp = self._cache[cache_key]
            if (datetime.utcnow() - timestamp).seconds < self._cache_ttl:
                return cached

        # Fetch 13F holdings from SEC
        holdings = await self.sec_client.get_latest_13f_holdings(cik)

        if not holdings:
            return {
                "error": "No 13F holdings found",
                "cik": cik,
            }

        # Get company info
        company_info = await self.sec_client.get_company_filings(cik)
        company_name = company_info.get("name", investor_name or f"CIK {cik}")

        # Get real-time prices for top holdings
        # First, map CUSIP to symbols
        symbols = await self._cusip_to_symbols([h["cusip"] for h in holdings[:15]])

        # Enrich with prices
        if symbols:
            prices = await self.yahoo_client.get_quotes(list(symbols.values()))

            for holding in holdings:
                cusip = holding.get("cusip", "")
                symbol = symbols.get(cusip, "")
                if symbol and symbol in prices:
                    price_data = prices[symbol]
                    holding["symbol"] = symbol
                    holding["current_price"] = price_data.get("price")
                    holding["daily_change_percent"] = price_data.get("change_percent")
                    holding["sector"] = price_data.get("sector", "")

        # Calculate portfolio performance
        total_daily_change = 0
        total_value = 0
        sector_weights = {}

        for h in holdings:
            if h.get("daily_change_percent") and h.get("weight_percent"):
                total_daily_change += h["daily_change_percent"] * h["weight_percent"] / 100

            if h.get("value"):
                total_value += h["value"]

            # Sector diversification
            sector = h.get("sector", "Unknown")
            if sector:
                sector_weights[sector] = sector_weights.get(sector, 0) + h.get("weight_percent", 0)

        # Get top sector
        top_sector = max(sector_weights.items(), key=lambda x: x[1])[0] if sector_weights else None

        result = {
            "cik": cik,
            "name": company_name,
            "manager": company_name,
            "description": f"13F Holdings for {company_name}",
            "strategy": "Institutional",
            "holdings_count": len(holdings),
            "holdings": holdings,
            "daily_return_percent": round(total_daily_change, 2),
            "total_value": total_value,
            "top_sector": top_sector,
            "sector_diversification": sector_weights,
            "filing_date": holdings[0].get("filing_date") if holdings else None,
            "data_source": "SEC EDGAR 13F",
            "last_updated": datetime.utcnow().isoformat(),
        }

        # Cache result
        self._cache[cache_key] = (result, datetime.utcnow())

        return result

    async def get_etf_portfolio(self, symbol: str) -> Dict[str, Any]:
        """Get any ETF's portfolio dynamically"""
        cache_key = f"etf_{symbol}"
        if cache_key in self._cache:
            cached, timestamp = self._cache[cache_key]
            if (datetime.utcnow() - timestamp).seconds < self._cache_ttl:
                return cached

        # Try ARK API first for ARK funds
        holdings = []
        if symbol.startswith("ARK"):
            holdings = await self.etf_client.get_ark_holdings(symbol)

        # Fallback to Yahoo Finance
        if not holdings:
            holdings = await self.yahoo_client.get_etf_holdings(symbol)

        if not holdings:
            return {"error": f"No holdings found for {symbol}"}

        # Get ETF info and prices
        quotes = await self.yahoo_client.get_quotes([symbol])
        etf_info = quotes.get(symbol, {})

        # Get prices for holdings
        holding_symbols = [h["symbol"] for h in holdings if h.get("symbol")]
        if holding_symbols:
            prices = await self.yahoo_client.get_quotes(holding_symbols)

            for h in holdings:
                sym = h.get("symbol")
                if sym and sym in prices:
                    h["current_price"] = prices[sym].get("price")
                    h["daily_change_percent"] = prices[sym].get("change_percent")
                    h["sector"] = prices[sym].get("sector", "")
                    if not h.get("name"):
                        h["name"] = prices[sym].get("name", "")

        # Calculate weighted return
        total_return = sum(
            (h.get("daily_change_percent") or 0) * (h.get("weight_percent") or 0) / 100
            for h in holdings
        )

        result = {
            "symbol": symbol,
            "name": etf_info.get("name", symbol),
            "manager": "ETF",
            "description": f"Holdings for {etf_info.get('name', symbol)}",
            "strategy": "ETF",
            "holdings_count": len(holdings),
            "holdings": holdings,
            "etf_price": etf_info.get("price"),
            "etf_change_percent": etf_info.get("change_percent"),
            "daily_return_percent": round(total_return, 2),
            "data_source": "Yahoo Finance / ARK API",
            "last_updated": datetime.utcnow().isoformat(),
        }

        self._cache[cache_key] = (result, datetime.utcnow())
        return result

    async def get_famous_portfolios(self) -> List[Dict[str, Any]]:
        """
        Get famous investor portfolios - ALL DATA IS DYNAMIC
        Fetches real 13F filings from SEC and ETF holdings from Yahoo.

        Returns one entry per (investor + ETF) in the curated universe even
        when the upstream fetch fails — failed entries carry
        ``status="unavailable"`` so the UI can render a placeholder with a
        retry button instead of silently dropping the row.
        """
        # 8 widely-followed 13F filers (public SEC CIK identifiers).
        famous_investors = [
            {"cik": "0001067983", "name": "Berkshire Hathaway", "manager": "Warren Buffett"},
            {"cik": "0001350694", "name": "Bridgewater Associates", "manager": "Ray Dalio"},
            {"cik": "0001649339", "name": "Scion Asset Management", "manager": "Michael Burry"},
            {"cik": "0001336528", "name": "Pershing Square", "manager": "Bill Ackman"},
            {"cik": "0001029160", "name": "ARK Investment Management", "manager": "Cathie Wood"},
            {"cik": "0001603466", "name": "Tiger Global Management", "manager": "Chase Coleman"},
            {"cik": "0001603835", "name": "Soros Fund Management", "manager": "George Soros"},
            {"cik": "0001656456", "name": "Appaloosa Management", "manager": "David Tepper"},
        ]

        # Popular broad-market + thematic ETFs.
        famous_etfs = ["ARKK", "SPY", "QQQ", "VTI", "VOO", "IWM", "DIA"]

        # SEC EDGAR enforces a 10 req/sec cap and is fussy with bursts; cap
        # in-flight 13F fetches so the universe expansion doesn't trip rate
        # limits.
        sec_semaphore = asyncio.Semaphore(4)

        async def fetch_investor(inv: Dict[str, str]) -> Dict[str, Any]:
            async with sec_semaphore:
                return await self.get_investor_portfolio(inv["cik"], inv["name"])

        investor_tasks = [fetch_investor(inv) for inv in famous_investors]
        etf_tasks = [self.get_etf_portfolio(etf) for etf in famous_etfs]

        results = await asyncio.gather(*investor_tasks, *etf_tasks, return_exceptions=True)

        portfolios: List[Dict[str, Any]] = []
        for i, result in enumerate(results):
            is_investor = i < len(famous_investors)
            spec_name = famous_investors[i]["name"] if is_investor else famous_etfs[i - len(famous_investors)]
            spec_manager = famous_investors[i]["manager"] if is_investor else None
            kind = "13f" if is_investor else "etf"

            if isinstance(result, Exception):
                err_message = str(result) or result.__class__.__name__
                portfolios.append({
                    "id": len(portfolios) + 1,
                    "name": spec_name,
                    "manager": spec_manager,
                    "type": kind,
                    "status": "unavailable",
                    "error": err_message,
                    "holdings": [],
                    "total_value": 0,
                })
                continue

            if not isinstance(result, dict) or result.get("error"):
                portfolios.append({
                    "id": len(portfolios) + 1,
                    "name": spec_name,
                    "manager": spec_manager,
                    "type": kind,
                    "status": "unavailable",
                    "error": (result.get("error") if isinstance(result, dict) else "unknown error")
                    or "Upstream data unavailable",
                    "holdings": [],
                    "total_value": 0,
                })
                continue

            result["id"] = len(portfolios) + 1
            result.setdefault("type", kind)
            result["status"] = "available"
            if is_investor:
                result["manager"] = spec_manager
            portfolios.append(result)

        return portfolios

    async def _cusip_to_symbols(self, cusips: List[str]) -> Dict[str, str]:
        """
        Convert CUSIP codes to stock symbols using SEC mapping
        Dynamic lookup - no hardcoded mappings
        """
        # SEC provides a CUSIP to ticker mapping
        # For simplicity, we'll try to look up each CUSIP
        # In production, you'd use a proper CUSIP database

        symbols = {}

        # Use OpenFIGI API for CUSIP to symbol lookup
        try:
            figi_url = "https://api.openfigi.com/v3/mapping"

            jobs = [{"idType": "ID_CUSIP", "idValue": cusip} for cusip in cusips if cusip]

            if not jobs:
                return {}

            async with aiohttp.ClientSession() as session:
                async with session.post(
                    figi_url,
                    json=jobs,
                    headers={"Content-Type": "application/json"},
                    timeout=aiohttp.ClientTimeout(total=30),
                ) as response:
                    if response.status == 200:
                        data = await response.json()

                        for i, result in enumerate(data):
                            if isinstance(result, dict) and "data" in result:
                                for item in result["data"]:
                                    ticker = item.get("ticker")
                                    if ticker:
                                        symbols[cusips[i]] = ticker
                                        break

                        return symbols
        except Exception as e:
            logger.error(f"CUSIP lookup error: {e}")

        return symbols


# Singleton instance
portfolio_service = DynamicPortfolioService()
