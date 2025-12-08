"""Yahoo Finance API client - Real-time data only, no fallbacks"""
import yfinance as yf
import aiohttp
import asyncio
import random
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from decimal import Decimal
from src.domain.entities.stock import Stock, StockPrice
from src.domain.value_objects.symbol import Symbol
import logging

logger = logging.getLogger(__name__)


class YahooFinanceClient:
    """Yahoo Finance API client - fetches real-time data only"""
    
    # Multiple User-Agent strings to rotate
    USER_AGENTS = [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15',
        'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    ]
    
    # Multiple API endpoints to try
    SEARCH_ENDPOINTS = [
        "https://query1.finance.yahoo.com/v1/finance/search",
        "https://query2.finance.yahoo.com/v1/finance/search",
    ]
    
    def __init__(self):
        self._cache_ttl = 60  # 1 minute for prices
        self._max_retries = 3
        self._retry_delay = 2  # seconds
    
    def _get_random_user_agent(self) -> str:
        """Get a random User-Agent string"""
        return random.choice(self.USER_AGENTS)
    
    async def _make_request_with_retry(
        self, 
        url: str, 
        params: dict, 
        max_retries: int = 3
    ) -> Optional[dict]:
        """Make HTTP request with retry logic"""
        for attempt in range(max_retries):
            for endpoint in self.SEARCH_ENDPOINTS if 'search' in url else [url]:
                try:
                    headers = {
                        'User-Agent': self._get_random_user_agent(),
                        'Accept': 'application/json',
                        'Accept-Language': 'en-US,en;q=0.9',
                        'Accept-Encoding': 'gzip, deflate, br',
                        'Connection': 'keep-alive',
                    }
                    
                    timeout = aiohttp.ClientTimeout(total=15)
                    async with aiohttp.ClientSession(headers=headers) as session:
                        async with session.get(endpoint, params=params, timeout=timeout) as response:
                            if response.status == 200:
                                return await response.json()
                            elif response.status == 429:  # Rate limited
                                wait_time = self._retry_delay * (attempt + 1)
                                logger.warning(f"Rate limited, waiting {wait_time}s before retry...")
                                await asyncio.sleep(wait_time)
                            else:
                                logger.warning(f"Request failed with status {response.status}")
                                
                except asyncio.TimeoutError:
                    logger.warning(f"Request timeout on attempt {attempt + 1}")
                except Exception as e:
                    logger.warning(f"Request error on attempt {attempt + 1}: {e}")
            
            # Wait before next retry attempt
            if attempt < max_retries - 1:
                await asyncio.sleep(self._retry_delay * (attempt + 1))
        
        return None
    
    async def search_stocks(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Search stocks using Yahoo Finance autocomplete API"""
        params = {
            'q': query,
            'quotesCount': limit,
            'newsCount': 0,
            'enableFuzzyQuery': 'false',
            'quotesQueryId': 'tss_match_phrase_query',
        }
        
        data = await self._make_request_with_retry(
            self.SEARCH_ENDPOINTS[0], 
            params,
            max_retries=self._max_retries
        )
        
        if not data:
            # If API fails, try yfinance directly for single symbol lookup
            return await self._search_with_yfinance(query, limit)
        
        quotes = data.get('quotes', [])
        results = []
        
        for quote in quotes[:limit]:
            symbol = quote.get('symbol', '')
            quote_type = quote.get('quoteType', '').upper()
            
            # Filter: only stocks (EQUITY), no complex symbols
            if (symbol and 
                quote_type in ['EQUITY', ''] and
                len(symbol) <= 10 and
                not any(c in symbol for c in ['=', '^']) and  # Exclude futures, indices
                symbol.replace('-', '').replace('.', '').isalnum()):
                results.append({
                    'symbol': symbol,
                    'name': quote.get('longname') or quote.get('shortname', ''),
                    'exchange': quote.get('exchange', ''),
                    'sector': quote.get('sector', ''),
                    'industry': quote.get('industry', ''),
                })
        
        return results
    
    async def _search_with_yfinance(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Fallback search using yfinance library directly"""
        results = []
        
        # Try to get info for the exact symbol
        try:
            ticker = yf.Ticker(query.upper())
            info = ticker.info
            
            if info and info.get('symbol'):
                results.append({
                    'symbol': info.get('symbol', query.upper()),
                    'name': info.get('longName') or info.get('shortName', ''),
                    'exchange': info.get('exchange', ''),
                    'sector': info.get('sector', ''),
                    'industry': info.get('industry', ''),
                })
        except Exception as e:
            logger.warning(f"yfinance search failed for {query}: {e}")
        
        return results[:limit]
    
    async def get_stock_info(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Get real-time stock information from Yahoo Finance"""
        max_retries = self._max_retries
        
        for attempt in range(max_retries):
            try:
                ticker = yf.Ticker(symbol.upper())
                info = ticker.info
                
                if info and (info.get('symbol') or info.get('shortName')):
                    return {
                        'symbol': info.get('symbol', symbol.upper()),
                        'name': info.get('longName') or info.get('shortName', ''),
                        'exchange': info.get('exchange', ''),
                        'sector': info.get('sector'),
                        'industry': info.get('industry'),
                        'market_cap': info.get('marketCap'),
                        'pe_ratio': info.get('trailingPE'),
                        'dividend_yield': info.get('dividendYield'),
                        'fifty_two_week_high': info.get('fiftyTwoWeekHigh'),
                        'fifty_two_week_low': info.get('fiftyTwoWeekLow'),
                    }
                
                logger.warning(f"No valid info returned for {symbol}")
                
            except Exception as e:
                logger.warning(f"Error fetching stock info for {symbol} (attempt {attempt + 1}): {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(self._retry_delay * (attempt + 1))
        
        return None
    
    async def get_current_price(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Get real-time current stock price from Yahoo Finance"""
        # Try HTTP API first (more reliable in Docker)
        price_data = await self._get_price_via_http(symbol)
        if price_data:
            return price_data
        
        # Fallback to yfinance library
        max_retries = self._max_retries
        
        for attempt in range(max_retries):
            try:
                ticker = yf.Ticker(symbol.upper())
                
                # Try getting intraday data first (more current)
                data = ticker.history(period="1d", interval="1m")
                
                if data.empty:
                    # Try daily data if intraday is not available
                    data = ticker.history(period="5d", interval="1d")
                
                if data.empty:
                    logger.warning(f"No price data available for {symbol} via yfinance")
                    if attempt < max_retries - 1:
                        await asyncio.sleep(self._retry_delay * (attempt + 1))
                        continue
                    return None
                
                latest = data.iloc[-1]
                
                return {
                    'price': float(latest['Close']),
                    'volume': int(latest['Volume']) if latest['Volume'] > 0 else 0,
                    'timestamp': datetime.utcnow(),
                    'open': float(latest['Open']),
                    'high': float(latest['High']),
                    'low': float(latest['Low']),
                    'close': float(latest['Close']),
                }
                
            except Exception as e:
                logger.warning(f"Error fetching price for {symbol} via yfinance (attempt {attempt + 1}): {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(self._retry_delay * (attempt + 1))
        
        return None
    
    async def _get_price_via_http(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Get price data via direct HTTP request to Yahoo Finance"""
        quote_url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol.upper()}"
        
        for attempt in range(self._max_retries):
            try:
                headers = {
                    'User-Agent': self._get_random_user_agent(),
                    'Accept': 'application/json',
                    'Accept-Language': 'en-US,en;q=0.9',
                }
                
                params = {
                    'interval': '1d',
                    'range': '5d',
                }
                
                timeout = aiohttp.ClientTimeout(total=15)
                async with aiohttp.ClientSession(headers=headers) as session:
                    async with session.get(quote_url, params=params, timeout=timeout) as response:
                        if response.status == 200:
                            data = await response.json()
                            
                            result = data.get('chart', {}).get('result', [])
                            if result:
                                meta = result[0].get('meta', {})
                                quote = result[0].get('indicators', {}).get('quote', [{}])[0]
                                
                                # Get the latest available price
                                close_prices = quote.get('close', [])
                                open_prices = quote.get('open', [])
                                high_prices = quote.get('high', [])
                                low_prices = quote.get('low', [])
                                volumes = quote.get('volume', [])
                                
                                # Find the last non-null values
                                price = None
                                for i in range(len(close_prices) - 1, -1, -1):
                                    if close_prices[i] is not None:
                                        price = close_prices[i]
                                        idx = i
                                        break
                                
                                if price is not None:
                                    return {
                                        'price': float(price),
                                        'volume': int(volumes[idx]) if idx < len(volumes) and volumes[idx] else 0,
                                        'timestamp': datetime.utcnow(),
                                        'open': float(open_prices[idx]) if idx < len(open_prices) and open_prices[idx] else float(price),
                                        'high': float(high_prices[idx]) if idx < len(high_prices) and high_prices[idx] else float(price),
                                        'low': float(low_prices[idx]) if idx < len(low_prices) and low_prices[idx] else float(price),
                                        'close': float(price),
                                    }
                        
                        elif response.status == 429:
                            wait_time = self._retry_delay * (attempt + 1)
                            logger.warning(f"Rate limited on price fetch, waiting {wait_time}s...")
                            await asyncio.sleep(wait_time)
                            continue
                            
            except Exception as e:
                logger.warning(f"HTTP price fetch error for {symbol} (attempt {attempt + 1}): {e}")
                if attempt < self._max_retries - 1:
                    await asyncio.sleep(self._retry_delay * (attempt + 1))
        
        return None
    
    async def get_historical_data(
        self,
        symbol: str,
        period: str = "1mo",
        interval: str = "1d",
    ) -> Optional[list[Dict[str, Any]]]:
        """Get real-time historical stock data from Yahoo Finance"""
        max_retries = self._max_retries
        
        for attempt in range(max_retries):
            try:
                ticker = yf.Ticker(symbol.upper())
                data = ticker.history(period=period, interval=interval)
                
                if data.empty:
                    logger.warning(f"No historical data available for {symbol}")
                    if attempt < max_retries - 1:
                        await asyncio.sleep(self._retry_delay * (attempt + 1))
                        continue
                    return None
                
                result = []
                for idx, row in data.iterrows():
                    result.append({
                        'timestamp': idx.to_pydatetime(),
                        'price': float(row['Close']),
                        'open': float(row['Open']),
                        'high': float(row['High']),
                        'low': float(row['Low']),
                        'close': float(row['Close']),
                        'volume': int(row['Volume']) if row['Volume'] > 0 else 0,
                    })
                
                return result
                
            except Exception as e:
                logger.warning(f"Error fetching historical data for {symbol} (attempt {attempt + 1}): {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(self._retry_delay * (attempt + 1))
        
        return None
    
    async def get_quote(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Get real-time quote data with extended information"""
        max_retries = self._max_retries
        
        for attempt in range(max_retries):
            try:
                ticker = yf.Ticker(symbol.upper())
                
                # Get both info and fast_info for comprehensive data
                info = ticker.info
                
                if not info:
                    if attempt < max_retries - 1:
                        await asyncio.sleep(self._retry_delay * (attempt + 1))
                        continue
                    return None
                
                return {
                    'symbol': info.get('symbol', symbol.upper()),
                    'name': info.get('longName') or info.get('shortName', ''),
                    'price': info.get('currentPrice') or info.get('regularMarketPrice'),
                    'previous_close': info.get('previousClose') or info.get('regularMarketPreviousClose'),
                    'open': info.get('open') or info.get('regularMarketOpen'),
                    'day_high': info.get('dayHigh') or info.get('regularMarketDayHigh'),
                    'day_low': info.get('dayLow') or info.get('regularMarketDayLow'),
                    'volume': info.get('volume') or info.get('regularMarketVolume'),
                    'market_cap': info.get('marketCap'),
                    'pe_ratio': info.get('trailingPE'),
                    'eps': info.get('trailingEps'),
                    'dividend_yield': info.get('dividendYield'),
                    'fifty_two_week_high': info.get('fiftyTwoWeekHigh'),
                    'fifty_two_week_low': info.get('fiftyTwoWeekLow'),
                    'average_volume': info.get('averageVolume'),
                    'exchange': info.get('exchange', ''),
                    'currency': info.get('currency', 'USD'),
                }
                
            except Exception as e:
                logger.warning(f"Error fetching quote for {symbol} (attempt {attempt + 1}): {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(self._retry_delay * (attempt + 1))
        
        return None
    
    def to_stock_entity(self, symbol: str, info: Dict[str, Any]) -> Stock:
        """Convert Yahoo Finance info to Stock entity"""
        return Stock(
            id=None,
            symbol=symbol.upper(),
            name=info.get('name', ''),
            exchange=info.get('exchange', ''),
            sector=info.get('sector'),
            industry=info.get('industry'),
        )
    
    def to_stock_price_entity(
        self,
        stock_id: int,
        price_data: Dict[str, Any],
    ) -> StockPrice:
        """Convert price data to StockPrice entity"""
        return StockPrice(
            stock_id=stock_id,
            price=Decimal(str(price_data['price'])),
            volume=price_data['volume'],
            timestamp=price_data['timestamp'],
            open_price=Decimal(str(price_data.get('open', price_data['price']))),
            high_price=Decimal(str(price_data.get('high', price_data['price']))),
            low_price=Decimal(str(price_data.get('low', price_data['price']))),
            close_price=Decimal(str(price_data.get('close', price_data['price']))),
        )
