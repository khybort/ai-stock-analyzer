"""
Additional Portfolio Data Sources
Multiple data providers for comprehensive portfolio information
"""
import aiohttp
import asyncio
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
import logging
from src.config import settings

logger = logging.getLogger(__name__)


class FinancialModelingPrepClient:
    """Financial Modeling Prep API for institutional holdings and ETF data"""
    
    BASE_URL = "https://financialmodelingprep.com/api/v3"
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or getattr(settings, 'FMP_API_KEY', None)
        self._rate_limit_delay = 0.2  # 5 requests/second
    
    async def _fetch_json(self, url: str, params: dict = None) -> Optional[dict]:
        """Fetch JSON from FMP API"""
        if not self.api_key:
            return None
        
        try:
            await asyncio.sleep(self._rate_limit_delay)
            timeout = aiohttp.ClientTimeout(total=20)
            async with aiohttp.ClientSession() as session:
                final_params = {"apikey": self.api_key}
                if params:
                    final_params.update(params)
                
                async with session.get(url, params=final_params, timeout=timeout) as response:
                    if response.status == 200:
                        return await response.json()
                    logger.warning(f"FMP API returned {response.status} for {url}")
                    return None
        except Exception as e:
            logger.error(f"FMP fetch error: {e}")
            return None
    
    async def get_institutional_holders(self, symbol: str) -> List[Dict[str, Any]]:
        """Get institutional holders for a stock"""
        url = f"{self.BASE_URL}/institutional-holder/{symbol}"
        data = await self._fetch_json(url)
        
        if not data or not isinstance(data, list):
            return []
        
        holders = []
        for h in data[:20]:  # Top 20
            holders.append({
                "organization": h.get("holder", ""),
                "shares": h.get("shares", 0),
                "value": h.get("value", 0),
                "percent_held": h.get("weightPercent", 0),
                "report_date": h.get("date", ""),
            })
        
        return holders
    
    async def get_etf_holdings(self, symbol: str) -> List[Dict[str, Any]]:
        """Get ETF holdings from FMP"""
        url = f"{self.BASE_URL}/etf-holder/{symbol}"
        data = await self._fetch_json(url)
        
        if not data or not isinstance(data, list):
            return []
        
        holdings = []
        for h in data:
            holdings.append({
                "symbol": h.get("asset", ""),
                "name": h.get("name", ""),
                "shares": h.get("sharesNumber", 0),
                "weight_percent": h.get("weightPercentage", 0),
                "market_value": h.get("marketValue", 0),
            })
        
        return holdings
    
    async def get_etf_profile(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Get ETF profile information"""
        url = f"{self.BASE_URL}/profile/{symbol}"
        data = await self._fetch_json(url)
        
        if not data or not isinstance(data, list) or not data:
            return None
        
        profile = data[0]
        return {
            "symbol": profile.get("symbol", ""),
            "name": profile.get("companyName", ""),
            "exchange": profile.get("exchangeShortName", ""),
            "sector": profile.get("sector", ""),
            "industry": profile.get("industry", ""),
            "description": profile.get("description", ""),
            "website": profile.get("website", ""),
            "ceo": profile.get("ceo", ""),
            "employees": profile.get("fullTimeEmployees", 0),
            "market_cap": profile.get("mktCap", 0),
        }
    
    async def search_institutions(self, query: str) -> List[Dict[str, Any]]:
        """Search for institutional investors"""
        # FMP doesn't have direct institution search, but we can search by stock
        # and get holders, then aggregate unique institutions
        url = f"{self.BASE_URL}/search"
        params = {"query": query, "limit": 50}
        data = await self._fetch_json(url, params)
        
        if not data or not isinstance(data, list):
            return []
        
        results = []
        for item in data:
            if item.get("type") == "stock":
                # Get institutional holders for this stock
                holders = await self.get_institutional_holders(item.get("symbol", ""))
                for holder in holders:
                    org = holder.get("organization", "")
                    if org and not any(r.get("name") == org for r in results):
                        results.append({
                            "name": org,
                            "type": "institution",
                        })
        
        return results[:30]


class AlphaVantageClient:
    """Alpha Vantage API for institutional ownership data"""
    
    BASE_URL = "https://www.alphavantage.co/query"
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or getattr(settings, 'ALPHA_VANTAGE_API_KEY', None)
        self._rate_limit_delay = 12  # 5 requests/minute (free tier)
    
    async def _fetch_json(self, params: dict) -> Optional[dict]:
        """Fetch JSON from Alpha Vantage"""
        if not self.api_key:
            return None
        
        try:
            await asyncio.sleep(self._rate_limit_delay)
            timeout = aiohttp.ClientTimeout(total=30)
            async with aiohttp.ClientSession() as session:
                final_params = {"apikey": self.api_key}
                final_params.update(params)
                
                async with session.get(self.BASE_URL, params=final_params, timeout=timeout) as response:
                    if response.status == 200:
                        data = await response.json()
                        # Check for API limit message
                        if "Note" in data or "Thank you" in str(data):
                            logger.warning("Alpha Vantage API limit reached")
                            return None
                        return data
                    return None
        except Exception as e:
            logger.error(f"Alpha Vantage fetch error: {e}")
            return None
    
    async def get_institutional_ownership(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Get institutional ownership data"""
        params = {
            "function": "INSTITUTIONAL_OWNERSHIP",
            "symbol": symbol,
        }
        data = await self._fetch_json(params)
        
        if not data:
            return None
        
        ownership_list = data.get("institutionalOwners", [])
        if not ownership_list:
            return None
        
        total_shares = sum(float(h.get("shares", 0)) for h in ownership_list)
        
        return {
            "symbol": symbol,
            "total_institutional_shares": total_shares,
            "top_holders": ownership_list[:10],
        }


class PolygonClient:
    """Polygon.io API for institutional data and market data"""
    
    BASE_URL = "https://api.polygon.io"
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or getattr(settings, 'POLYGON_API_KEY', None)
        self._rate_limit_delay = 0.1  # 10 requests/second
    
    async def _fetch_json(self, endpoint: str, params: dict = None) -> Optional[dict]:
        """Fetch JSON from Polygon API"""
        if not self.api_key:
            return None
        
        try:
            await asyncio.sleep(self._rate_limit_delay)
            timeout = aiohttp.ClientTimeout(total=20)
            async with aiohttp.ClientSession() as session:
                final_params = {"apiKey": self.api_key}
                if params:
                    final_params.update(params)
                
                url = f"{self.BASE_URL}{endpoint}"
                async with session.get(url, params=final_params, timeout=timeout) as response:
                    if response.status == 200:
                        return await response.json()
                    return None
        except Exception as e:
            logger.error(f"Polygon fetch error: {e}")
            return None
    
    async def get_ticker_details(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Get detailed ticker information"""
        endpoint = f"/v3/reference/tickers/{symbol}"
        data = await self._fetch_json(endpoint)
        
        if not data or data.get("status") != "OK":
            return None
        
        result = data.get("results", {})
        return {
            "symbol": result.get("ticker", ""),
            "name": result.get("name", ""),
            "market": result.get("market", ""),
            "locale": result.get("locale", ""),
            "primary_exchange": result.get("primary_exchange", ""),
            "type": result.get("type", ""),
            "active": result.get("active", False),
            "currency": result.get("currency_name", ""),
            "market_cap": result.get("market_cap", 0),
            "description": result.get("description", ""),
            "homepage_url": result.get("homepage_url", ""),
            "total_employees": result.get("total_employees", 0),
            "list_date": result.get("list_date", ""),
        }
    
    async def search_tickers(self, query: str, market: str = "stocks") -> List[Dict[str, Any]]:
        """Search for tickers"""
        endpoint = "/v3/reference/tickers"
        params = {
            "search": query,
            "market": market,
            "active": "true",
            "limit": 50,
        }
        data = await self._fetch_json(endpoint, params)
        
        if not data or data.get("status") != "OK":
            return []
        
        results = data.get("results", [])
        return [
            {
                "ticker": r.get("ticker", ""),
                "name": r.get("name", ""),
                "market": r.get("market", ""),
                "locale": r.get("locale", ""),
                "primary_exchange": r.get("primary_exchange", ""),
                "type": r.get("type", ""),
                "active": r.get("active", False),
            }
            for r in results
        ]


class QuandlClient:
    """Quandl/Nasdaq Data Link API for institutional holdings"""
    
    BASE_URL = "https://data.nasdaq.com/api/v3"
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or getattr(settings, 'QUANDL_API_KEY', None)
        self._rate_limit_delay = 0.5  # 2 requests/second
    
    async def _fetch_json(self, endpoint: str, params: dict = None) -> Optional[dict]:
        """Fetch JSON from Quandl API"""
        if not self.api_key:
            return None
        
        try:
            await asyncio.sleep(self._rate_limit_delay)
            timeout = aiohttp.ClientTimeout(total=20)
            async with aiohttp.ClientSession() as session:
                final_params = {"api_key": self.api_key}
                if params:
                    final_params.update(params)
                
                url = f"{self.BASE_URL}{endpoint}"
                async with session.get(url, params=final_params, timeout=timeout) as response:
                    if response.status == 200:
                        return await response.json()
                    return None
        except Exception as e:
            logger.error(f"Quandl fetch error: {e}")
            return None
    
    async def get_institutional_holdings(self, cik: str) -> Optional[Dict[str, Any]]:
        """Get institutional holdings by CIK"""
        endpoint = f"/datasets/SEC/{cik}_13F"
        params = {
            "limit": 100,
            "order": "desc",
        }
        data = await self._fetch_json(endpoint, params)
        
        if not data or "dataset" not in data:
            return None
        
        dataset = data["dataset"]
        return {
            "cik": cik,
            "name": dataset.get("name", ""),
            "data": dataset.get("data", []),
            "column_names": dataset.get("column_names", []),
        }


class ETFDatabaseClient:
    """ETF Database and ETF.com for comprehensive ETF information"""
    
    # Using ETF.com public data and ETF Database APIs
    ETF_DB_BASE = "https://etfdb.com/api"
    
    async def get_etf_details(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Get comprehensive ETF details"""
        try:
            # ETF.com scraping or API (if available)
            # For now, we'll use Yahoo Finance as primary and enhance with other sources
            return None
        except Exception as e:
            logger.error(f"ETF Database fetch error: {e}")
            return None


class EnhancedPortfolioDataService:
    """
    Enhanced Portfolio Data Service
    Aggregates data from multiple sources for comprehensive portfolio information
    """
    
    def __init__(self):
        from src.infrastructure.external.portfolio_data import (
            SECEdgarClient, YahooFinanceClient, ETFDataClient
        )
        
        self.sec_client = SECEdgarClient()
        self.yahoo_client = YahooFinanceClient()
        self.etf_client = ETFDataClient()
        self.fmp_client = FinancialModelingPrepClient()
        self.alpha_vantage_client = AlphaVantageClient()
        self.polygon_client = PolygonClient()
        self.quandl_client = QuandlClient()
        self._cache = {}
        self._cache_ttl = 1800  # 30 min cache
    
    async def get_comprehensive_investor_portfolio(
        self, 
        cik: str, 
        investor_name: str = ""
    ) -> Dict[str, Any]:
        """
        Get comprehensive investor portfolio from multiple sources
        """
        cache_key = f"comprehensive_portfolio_{cik}"
        if cache_key in self._cache:
            cached, timestamp = self._cache[cache_key]
            if (datetime.utcnow() - timestamp).seconds < self._cache_ttl:
                return cached
        
        # Primary source: SEC EDGAR
        from src.infrastructure.external.portfolio_data import DynamicPortfolioService
        base_service = DynamicPortfolioService()
        base_portfolio = await base_service.get_investor_portfolio(cik, investor_name)
        
        if "error" in base_portfolio:
            return base_portfolio
        
        # Enhance with additional data sources
        enhanced_portfolio = base_portfolio.copy()
        
        # Get company filings for additional info
        company_info = await self.sec_client.get_company_filings(cik)
        if company_info:
            enhanced_portfolio["company_info"] = {
                "sic": company_info.get("sic", ""),
                "sic_description": company_info.get("sicDescription", ""),
                "state_of_incorporation": company_info.get("stateOfIncorporation", ""),
                "state_of_incorporation_description": company_info.get("stateOfIncorporationDescription", ""),
            }
        
        # Get historical 13F filings for turnover analysis
        filings_data = company_info.get("filings", {}).get("recent", {})
        forms = filings_data.get("form", [])
        dates = filings_data.get("filingDate", [])
        
        # Find last 4 quarters of 13F filings
        recent_13fs = []
        for i, form in enumerate(forms):
            if form in ["13F-HR", "13F-HR/A"] and i < len(dates):
                recent_13fs.append({
                    "form": form,
                    "date": dates[i],
                    "accession": filings_data.get("accessionNumber", [])[i] if i < len(filings_data.get("accessionNumber", [])) else None,
                })
                if len(recent_13fs) >= 4:
                    break
        
        enhanced_portfolio["filing_history"] = recent_13fs
        
        # Calculate portfolio metrics
        holdings = enhanced_portfolio.get("holdings", [])
        if holdings:
            # Market cap distribution
            market_caps = []
            for h in holdings:
                if h.get("market_cap"):
                    market_caps.append(h["market_cap"])
            
            if market_caps:
                enhanced_portfolio["market_cap_distribution"] = {
                    "large_cap": sum(1 for mc in market_caps if mc >= 10e9),
                    "mid_cap": sum(1 for mc in market_caps if 2e9 <= mc < 10e9),
                    "small_cap": sum(1 for mc in market_caps if mc < 2e9),
                }
            
            # Industry breakdown (more detailed)
            industry_weights = {}
            for h in holdings:
                industry = h.get("industry", "Unknown")
                weight = h.get("weight_percent", 0)
                industry_weights[industry] = industry_weights.get(industry, 0) + weight
            
            enhanced_portfolio["industry_diversification"] = industry_weights
            
            # Geographic allocation (if available)
            # This would require additional data sources
        
        # Cache result
        self._cache[cache_key] = (enhanced_portfolio, datetime.utcnow())
        
        return enhanced_portfolio
    
    async def get_comprehensive_etf_portfolio(self, symbol: str) -> Dict[str, Any]:
        """
        Get comprehensive ETF portfolio from multiple sources
        """
        cache_key = f"comprehensive_etf_{symbol}"
        if cache_key in self._cache:
            cached, timestamp = self._cache[cache_key]
            if (datetime.utcnow() - timestamp).seconds < self._cache_ttl:
                return cached
        
        # Primary source: Yahoo Finance
        from src.infrastructure.external.portfolio_data import DynamicPortfolioService
        base_service = DynamicPortfolioService()
        base_portfolio = await base_service.get_etf_portfolio(symbol)
        
        if "error" in base_portfolio:
            return base_portfolio
        
        enhanced_portfolio = base_portfolio.copy()
        
        # Enhance with FMP data
        fmp_holdings = await self.fmp_client.get_etf_holdings(symbol)
        if fmp_holdings:
            # Merge holdings (FMP might have more detailed data)
            enhanced_portfolio["fmp_holdings"] = fmp_holdings
        
        fmp_profile = await self.fmp_client.get_etf_profile(symbol)
        if fmp_profile:
            enhanced_portfolio["profile"] = fmp_profile
        
        # Enhance with Polygon data
        polygon_details = await self.polygon_client.get_ticker_details(symbol)
        if polygon_details:
            enhanced_portfolio["polygon_details"] = polygon_details
        
        # Get ETF-specific metrics from Yahoo Finance
        quotes = await self.yahoo_client.get_quotes([symbol])
        etf_info = quotes.get(symbol, {})
        
        if etf_info:
            enhanced_portfolio["etf_metrics"] = {
                "market_cap": etf_info.get("market_cap", 0),
                "volume": etf_info.get("volume", 0),
                "average_volume": etf_info.get("averageVolume", 0),
            }
        
        # Cache result
        self._cache[cache_key] = (enhanced_portfolio, datetime.utcnow())
        
        return enhanced_portfolio
    
    async def enhanced_search_investors(
        self, 
        query: str,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Enhanced search with multiple sources and filtering
        """
        results = []
        
        # Primary: SEC EDGAR search
        sec_results = await self.sec_client.search_companies(query, "13F")
        results.extend(sec_results)
        
        # Secondary: FMP search (if available)
        if self.fmp_client.api_key:
            fmp_results = await self.fmp_client.search_institutions(query)
            # Convert FMP format to our format
            for r in fmp_results:
                if not any(res.get("name") == r.get("name") for res in results):
                    results.append({
                        "name": r.get("name", ""),
                        "type": "institution",
                        "source": "fmp",
                    })
        
        # Tertiary: Polygon search
        if self.polygon_client.api_key:
            polygon_results = await self.polygon_client.search_tickers(query)
            for r in polygon_results:
                if r.get("type") in ["ETF", "FUND"]:
                    if not any(res.get("name") == r.get("name") for res in results):
                        results.append({
                            "name": r.get("name", ""),
                            "ticker": r.get("ticker", ""),
                            "type": "etf",
                            "source": "polygon",
                        })
        
        # Apply filters if provided
        if filters:
            if filters.get("type"):
                results = [r for r in results if r.get("type") == filters["type"]]
            
            if filters.get("min_aum"):
                # This would require fetching portfolio data - expensive
                # For now, we'll skip this filter
                pass
        
        # Remove duplicates and sort by relevance
        seen = set()
        unique_results = []
        for r in results:
            key = (r.get("name", ""), r.get("cik", ""), r.get("ticker", ""))
            if key not in seen:
                seen.add(key)
                unique_results.append(r)
        
        # Sort by relevance
        query_lower = query.lower()
        def relevance_score(r):
            name = (r.get("name") or "").lower()
            ticker = (r.get("ticker") or "").lower()
            score = 0
            if query_lower == name or query_lower == ticker:
                score += 100
            elif name.startswith(query_lower) or ticker.startswith(query_lower):
                score += 50
            elif query_lower in name or query_lower in ticker:
                score += 25
            return score
        
        unique_results.sort(key=relevance_score, reverse=True)
        
        return unique_results[:100]  # Return more results
    
    async def get_portfolio_performance_history(
        self,
        cik: str,
        periods: int = 4
    ) -> List[Dict[str, Any]]:
        """
        Get historical portfolio performance from multiple 13F filings
        """
        # Get company filings
        company_info = await self.sec_client.get_company_filings(cik)
        if not company_info:
            return []
        
        filings_data = company_info.get("filings", {}).get("recent", {})
        forms = filings_data.get("form", [])
        accessions = filings_data.get("accessionNumber", [])
        dates = filings_data.get("filingDate", [])
        
        history = []
        cik_padded = cik.zfill(10)
        
        # Get last N 13F filings
        count = 0
        for i, form in enumerate(forms):
            if form in ["13F-HR", "13F-HR/A"] and count < periods:
                if i < len(accessions) and i < len(dates):
                    acc_clean = accessions[i].replace("-", "")
                    
                    # Fetch holdings for this filing
                    info_url = f"https://data.sec.gov/Archives/edgar/data/{cik_padded}/{acc_clean}/infotable.json"
                    holdings_data = await self.sec_client._fetch_json(info_url)
                    
                    if holdings_data:
                        # Parse holdings using the same method as SECEdgarClient
                        holdings = []
                        info_tables = holdings_data.get("infoTable", [])
                        if isinstance(info_tables, dict):
                            info_tables = [info_tables]
                        
                        total_value = sum(
                            float(h.get("value", 0)) * 1000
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
                            
                            holdings.append({
                                "name": holding.get("nameOfIssuer", "Unknown"),
                                "cusip": holding.get("cusip", ""),
                                "value": value,
                                "shares": shares,
                                "weight_percent": round(weight, 2),
                            })
                        
                        holdings.sort(key=lambda x: x["value"], reverse=True)
                        
                        # Calculate total value
                        total_value = sum(h.get("value", 0) for h in holdings)
                        
                        history.append({
                            "filing_date": dates[i],
                            "total_value": total_value,
                            "holdings_count": len(holdings),
                            "top_holdings": holdings[:5],
                        })
                        count += 1
        
        return history
    
    async def calculate_portfolio_metrics(self, holdings: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Calculate comprehensive portfolio metrics
        """
        if not holdings:
            return {}
        
        metrics = {
            "total_holdings": len(holdings),
            "total_value": sum(h.get("value", 0) for h in holdings),
            "sector_concentration": {},
            "industry_concentration": {},
            "top_10_concentration": 0,
            "top_5_concentration": 0,
        }
        
        # Sector and industry breakdown
        for h in holdings:
            sector = h.get("sector", "Unknown")
            industry = h.get("industry", "Unknown")
            weight = h.get("weight_percent", 0)
            
            metrics["sector_concentration"][sector] = metrics["sector_concentration"].get(sector, 0) + weight
            metrics["industry_concentration"][industry] = metrics["industry_concentration"].get(industry, 0) + weight
        
        # Top holdings concentration
        sorted_holdings = sorted(holdings, key=lambda x: x.get("weight_percent", 0), reverse=True)
        metrics["top_5_concentration"] = sum(h.get("weight_percent", 0) for h in sorted_holdings[:5])
        metrics["top_10_concentration"] = sum(h.get("weight_percent", 0) for h in sorted_holdings[:10])
        
        # Herfindahl-Hirschman Index (HHI) for concentration
        hhi = sum((h.get("weight_percent", 0) / 100) ** 2 for h in holdings) * 10000
        metrics["hhi"] = round(hhi, 2)
        
        # Diversification score (lower HHI = more diversified)
        metrics["diversification_score"] = max(0, 100 - (hhi / 100))
        
        return metrics


# Singleton instance
enhanced_portfolio_service = EnhancedPortfolioDataService()

