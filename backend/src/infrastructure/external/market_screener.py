"""
Market Screener - Discover stocks across the entire market
Uses Yahoo Finance real-time screener API
NO hardcoded stocks - 100% dynamic from real market data
"""
import aiohttp
import asyncio
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class MarketScreener:
    """
    Real-time market screener using Yahoo Finance
    Discovers stocks based on various criteria
    """
    
    USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    
    # Yahoo Finance Screener endpoints
    SCREENER_URL = "https://query1.finance.yahoo.com/v1/finance/screener/predefined/saved"
    QUOTE_URL = "https://query1.finance.yahoo.com/v7/finance/quote"
    TRENDING_URL = "https://query1.finance.yahoo.com/v1/finance/trending/US"
    MOVERS_URL = "https://query1.finance.yahoo.com/v1/finance/marketSummary"
    
    # Screener types available from Yahoo
    SCREENER_TYPES = {
        "day_gainers": "Day Gainers - Stocks up more than 3%",
        "day_losers": "Day Losers - Stocks down more than 3%",
        "most_actives": "Most Active - Highest trading volume",
        "undervalued_growth_stocks": "Undervalued Growth - Low P/E with growth",
        "growth_technology_stocks": "Growth Tech - Technology sector growth",
        "undervalued_large_caps": "Undervalued Large Caps - Big companies, low valuation",
        "aggressive_small_caps": "Aggressive Small Caps - High risk, high reward",
        "small_cap_gainers": "Small Cap Gainers - Small companies moving up",
        "top_mutual_funds": "Top Mutual Funds",
        "portfolio_anchors": "Portfolio Anchors - Stable dividend stocks",
        "solid_large_growth_funds": "Solid Large Growth Funds",
        "solid_midcap_growth_funds": "Solid Midcap Growth Funds",
        "conservative_foreign_funds": "Conservative Foreign Funds",
        "high_yield_bond": "High Yield Bonds",
    }
    
    # Risk-based screener mapping
    RISK_PROFILES = {
        "conservative": ["portfolio_anchors", "undervalued_large_caps", "high_yield_bond"],
        "moderate": ["undervalued_growth_stocks", "most_actives", "solid_large_growth_funds"],
        "aggressive": ["aggressive_small_caps", "growth_technology_stocks", "small_cap_gainers"],
        "very_aggressive": ["day_gainers", "aggressive_small_caps", "growth_technology_stocks"],
    }
    
    def __init__(self):
        self._cache = {}
        self._cache_ttl = 300  # 5 minutes
    
    def _get_headers(self) -> dict:
        return {
            'User-Agent': self.USER_AGENT,
            'Accept': 'application/json',
        }
    
    async def _http_get(self, url: str, params: dict = None) -> Optional[dict]:
        """Make HTTP GET request"""
        try:
            timeout = aiohttp.ClientTimeout(total=15)
            async with aiohttp.ClientSession(headers=self._get_headers()) as session:
                async with session.get(url, params=params, timeout=timeout) as response:
                    if response.status == 200:
                        return await response.json()
                    else:
                        logger.warning(f"HTTP {response.status} for {url}")
        except asyncio.TimeoutError:
            logger.warning(f"Timeout for {url}")
        except Exception as e:
            logger.error(f"Error fetching {url}: {e}")
        return None
    
    async def get_screener(self, screener_type: str, count: int = 25) -> List[Dict[str, Any]]:
        """
        Get stocks from a specific Yahoo Finance screener
        Returns real market data, no hardcoded values
        """
        cache_key = f"screener_{screener_type}_{count}"
        
        # Check cache
        if cache_key in self._cache:
            cached_time, cached_data = self._cache[cache_key]
            if (datetime.utcnow() - cached_time).seconds < self._cache_ttl:
                return cached_data
        
        url = f"{self.SCREENER_URL}?scrIds={screener_type}&count={count}"
        data = await self._http_get(url)
        
        if not data:
            return []
        
        results = []
        try:
            quotes = data.get('finance', {}).get('result', [{}])[0].get('quotes', [])
            
            for quote in quotes:
                results.append({
                    'symbol': quote.get('symbol', ''),
                    'name': quote.get('shortName') or quote.get('longName', ''),
                    'price': quote.get('regularMarketPrice', 0),
                    'change': quote.get('regularMarketChange', 0),
                    'change_percent': quote.get('regularMarketChangePercent', 0),
                    'volume': quote.get('regularMarketVolume', 0),
                    'market_cap': quote.get('marketCap', 0),
                    'pe_ratio': quote.get('trailingPE'),
                    'sector': quote.get('sector', ''),
                    'industry': quote.get('industry', ''),
                    'fifty_two_week_high': quote.get('fiftyTwoWeekHigh'),
                    'fifty_two_week_low': quote.get('fiftyTwoWeekLow'),
                })
            
            # Cache results
            self._cache[cache_key] = (datetime.utcnow(), results)
            
        except Exception as e:
            logger.error(f"Error parsing screener data: {e}")
        
        return results
    
    async def get_trending(self, count: int = 20) -> List[Dict[str, Any]]:
        """Get real trending stocks from Yahoo Finance"""
        data = await self._http_get(self.TRENDING_URL)
        
        if not data:
            return []
        
        results = []
        try:
            quotes = data.get('finance', {}).get('result', [{}])[0].get('quotes', [])
            symbols = [q.get('symbol') for q in quotes if q.get('symbol')][:count]
            
            # Get full quote data for these symbols
            if symbols:
                quote_data = await self._http_get(
                    self.QUOTE_URL,
                    params={'symbols': ','.join(symbols)}
                )
                
                if quote_data:
                    for quote in quote_data.get('quoteResponse', {}).get('result', []):
                        results.append({
                            'symbol': quote.get('symbol', ''),
                            'name': quote.get('shortName') or quote.get('longName', ''),
                            'price': quote.get('regularMarketPrice', 0),
                            'change': quote.get('regularMarketChange', 0),
                            'change_percent': quote.get('regularMarketChangePercent', 0),
                            'volume': quote.get('regularMarketVolume', 0),
                            'market_cap': quote.get('marketCap', 0),
                        })
        except Exception as e:
            logger.error(f"Error getting trending: {e}")
        
        return results
    
    async def get_day_gainers(self, count: int = 25) -> List[Dict[str, Any]]:
        """Get today's top gaining stocks"""
        return await self.get_screener("day_gainers", count)
    
    async def get_day_losers(self, count: int = 25) -> List[Dict[str, Any]]:
        """Get today's top losing stocks"""
        return await self.get_screener("day_losers", count)
    
    async def get_most_active(self, count: int = 25) -> List[Dict[str, Any]]:
        """Get most actively traded stocks"""
        return await self.get_screener("most_actives", count)
    
    async def get_by_risk_profile(
        self, 
        risk_level: str, 
        count: int = 10
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        Get stocks matching a user's risk profile
        
        risk_level: conservative, moderate, aggressive, very_aggressive
        """
        if risk_level not in self.RISK_PROFILES:
            risk_level = "moderate"
        
        screener_types = self.RISK_PROFILES[risk_level]
        results = {}
        
        for screener_type in screener_types:
            stocks = await self.get_screener(screener_type, count)
            results[screener_type] = stocks
            await asyncio.sleep(0.3)  # Rate limit
        
        return results
    
    async def discover_stocks(
        self,
        sector: str = None,
        min_price: float = None,
        max_price: float = None,
        min_volume: int = None,
        min_market_cap: int = None,
        risk_level: str = None,
        rsi_min: float = None,
        rsi_max: float = None,
        macd_signal: str = None,
        trend_direction: str = None,
    ) -> List[Dict[str, Any]]:
        """
        Advanced stock discovery with filters
        Combines multiple screeners for comprehensive results
        """
        all_stocks = []
        
        # Get from multiple sources
        if risk_level:
            risk_stocks = await self.get_by_risk_profile(risk_level, 15)
            for stocks in risk_stocks.values():
                all_stocks.extend(stocks)
        else:
            # Default: get most active and gainers
            active = await self.get_most_active(20)
            gainers = await self.get_day_gainers(20)
            trending = await self.get_trending(20)
            
            all_stocks.extend(active)
            all_stocks.extend(gainers)
            all_stocks.extend(trending)
        
        # Remove duplicates
        seen = set()
        unique_stocks = []
        for stock in all_stocks:
            if stock['symbol'] not in seen:
                seen.add(stock['symbol'])
                unique_stocks.append(stock)
        
        # Apply filters
        filtered = []
        for stock in unique_stocks:
            if sector and stock.get('sector', '').lower() != sector.lower():
                continue
            if min_price and stock.get('price', 0) < min_price:
                continue
            if max_price and stock.get('price', 0) > max_price:
                continue
            if min_volume and stock.get('volume', 0) < min_volume:
                continue
            if min_market_cap and stock.get('market_cap', 0) < min_market_cap:
                continue
            filtered.append(stock)
        
        # Apply technical indicator filters if provided
        if rsi_min is not None or rsi_max is not None or macd_signal or trend_direction:
            from src.infrastructure.external.stock_data_factory import get_stock_data_client
            from src.infrastructure.services.technical_analysis import TechnicalAnalysisService
            
            yahoo_client = get_stock_data_client()
            tech_filtered = []
            
            for stock in filtered if filtered else unique_stocks:
                try:
                    # Get historical data for technical analysis
                    symbol = stock.get('symbol')
                    if not symbol:
                        continue
                    
                    historical = await yahoo_client.get_historical_data(symbol, "3mo", "1d")
                    if not historical or len(historical) < 20:
                        continue
                    
                    prices = [h["close"] for h in historical if h.get("close")]
                    if len(prices) < 20:
                        continue
                    
                    # Calculate technical indicators
                    rsi = TechnicalAnalysisService.calculate_rsi(prices)
                    macd = TechnicalAnalysisService.calculate_macd(prices)
                    trend = TechnicalAnalysisService.analyze_trend(prices)
                    
                    # Apply RSI filter
                    if rsi_min is not None and (rsi is None or rsi < rsi_min):
                        continue
                    if rsi_max is not None and (rsi is None or rsi > rsi_max):
                        continue
                    
                    # Apply MACD filter
                    if macd_signal:
                        if macd_signal == "bullish" and (not macd or macd.get("histogram", 0) <= 0):
                            continue
                        elif macd_signal == "bearish" and (not macd or macd.get("histogram", 0) >= 0):
                            continue
                    
                    # Apply trend filter
                    if trend_direction:
                        trend_type = trend.get("trend", "neutral")
                        if trend_direction == "uptrend" and trend_type not in ["uptrend", "strong_uptrend"]:
                            continue
                        elif trend_direction == "downtrend" and trend_type not in ["downtrend", "strong_downtrend"]:
                            continue
                        elif trend_direction == "neutral" and trend_type != "neutral":
                            continue
                    
                    # Add technical indicators to stock data
                    stock["rsi"] = rsi
                    stock["macd"] = macd
                    stock["trend"] = trend
                    tech_filtered.append(stock)
                    
                    # Rate limiting
                    await asyncio.sleep(0.1)
                    
                except Exception as e:
                    logger.debug(f"Error calculating technical indicators for {stock.get('symbol')}: {e}")
                    continue
            
            return tech_filtered[:30] if tech_filtered else (filtered if filtered else unique_stocks[:30])
        
        return filtered if filtered else unique_stocks[:30]
    
    async def get_sector_leaders(self, sector: str, count: int = 10) -> List[Dict[str, Any]]:
        """Get top stocks in a specific sector"""
        # Get from growth and value screeners
        growth = await self.get_screener("undervalued_growth_stocks", 50)
        
        # Filter by sector
        sector_stocks = [s for s in growth if sector.lower() in s.get('sector', '').lower()]
        
        return sector_stocks[:count]
    
    async def discover_universe(self, target: int = 150) -> List[str]:
        """Build a broad symbol universe for signal scanning.

        Union of trending + day_gainers + day_losers + most_actives +
        undervalued_growth + aggressive_small_caps + small_cap_gainers.
        Returns deduped symbols, capped to `target`. Symbols only — no quotes —
        so downstream worker fetches OHLCV per symbol independently.
        """
        async def safe_screener(name: str, count: int) -> List[Dict[str, Any]]:
            try:
                return await self.get_screener(name, count)
            except Exception as e:
                logger.warning(f"discover_universe screener {name} failed: {e}")
                return []

        # Pull in parallel — each request hits Yahoo independently
        trending_task = self.get_trending(30)
        screeners = [
            ("day_gainers", 30),
            ("day_losers", 25),
            ("most_actives", 30),
            ("undervalued_growth_stocks", 25),
            ("aggressive_small_caps", 20),
            ("small_cap_gainers", 20),
        ]
        screener_tasks = [safe_screener(name, count) for name, count in screeners]

        results = await asyncio.gather(trending_task, *screener_tasks, return_exceptions=True)

        seen: set[str] = set()
        ordered: List[str] = []
        # Trending first (highest priority)
        for batch in results:
            if isinstance(batch, Exception) or not batch:
                continue
            for entry in batch:
                sym = (entry.get("symbol") or "").upper().strip()
                if not sym or sym in seen:
                    continue
                # Skip obvious crypto / futures / indices (Yahoo returns ^GSPC etc.)
                if sym.startswith("^") or "=" in sym or "-USD" in sym:
                    continue
                seen.add(sym)
                ordered.append(sym)
                if len(ordered) >= target:
                    return ordered
        return ordered

    def get_available_screeners(self) -> Dict[str, str]:
        """Get list of available screener types"""
        return self.SCREENER_TYPES.copy()
    
    def get_risk_profiles(self) -> Dict[str, List[str]]:
        """Get available risk profiles and their screeners"""
        return self.RISK_PROFILES.copy()


# Singleton instance
market_screener = MarketScreener()

