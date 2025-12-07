"""Yahoo Finance API client"""
import yfinance as yf
import aiohttp
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from decimal import Decimal
from src.domain.entities.stock import Stock, StockPrice
from src.domain.value_objects.symbol import Symbol


class YahooFinanceClient:
    """Yahoo Finance API client"""
    
    def __init__(self):
        self._cache_ttl = 60  # 1 minute for prices
        self._autocomplete_url = "https://query1.finance.yahoo.com/v1/finance/search"
    
    async def search_stocks(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Search stocks using Yahoo Finance autocomplete API with fallback"""
        # Try Yahoo Finance API first
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Accept': 'application/json',
            }
            async with aiohttp.ClientSession(headers=headers) as session:
                params = {
                    'q': query,
                    'quotesCount': limit,
                    'newsCount': 0,
                }
                async with session.get(self._autocomplete_url, params=params, timeout=aiohttp.ClientTimeout(total=10)) as response:
                    if response.status == 200:
                        data = await response.json()
                        quotes = data.get('quotes', [])
                        
                        results = []
                        for quote in quotes[:limit]:
                            symbol = quote.get('symbol', '')
                            quote_type = quote.get('quoteType', '').upper()
                            # Filter: only stocks (not options, ETFs, etc.), no dots, valid format
                            if (symbol and 
                                '.' not in symbol and 
                                quote_type in ['EQUITY', ''] and
                                len(symbol) <= 10 and  # Reasonable symbol length
                                symbol.replace('-', '').isalnum()):  # Alphanumeric with optional dash
                                results.append({
                                    'symbol': symbol,
                                    'name': quote.get('longname') or quote.get('shortname', ''),
                                    'exchange': quote.get('exchange', ''),
                                    'sector': quote.get('sector', ''),
                                    'industry': quote.get('industry', ''),
                                })
                        
                        if results:
                            return results
        except Exception as e:
            print(f"Error searching stocks for {query}: {e}")
        
        # Fallback to common stocks
        return await self._fallback_search(query, limit)
    
    async def _fallback_search(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Fallback search using yfinance for common stocks"""
        common_stocks = {
            'AAPL': {'name': 'Apple Inc.', 'exchange': 'NASDAQ'},
            'MSFT': {'name': 'Microsoft Corporation', 'exchange': 'NASDAQ'},
            'GOOGL': {'name': 'Alphabet Inc.', 'exchange': 'NASDAQ'},
            'AMZN': {'name': 'Amazon.com Inc.', 'exchange': 'NASDAQ'},
            'TSLA': {'name': 'Tesla, Inc.', 'exchange': 'NASDAQ'},
            'NVDA': {'name': 'NVIDIA Corporation', 'exchange': 'NASDAQ'},
            'META': {'name': 'Meta Platforms, Inc.', 'exchange': 'NASDAQ'},
            'JPM': {'name': 'JPMorgan Chase & Co.', 'exchange': 'NYSE'},
            'V': {'name': 'Visa Inc.', 'exchange': 'NYSE'},
            'JNJ': {'name': 'Johnson & Johnson', 'exchange': 'NYSE'},
        }
        
        query_upper = query.upper()
        results = []
        
        # Exact match first
        if query_upper in common_stocks:
            stock_info = common_stocks[query_upper]
            try:
                ticker = yf.Ticker(query_upper)
                info = ticker.info
                results.append({
                    'symbol': query_upper,
                    'name': info.get('longName') or stock_info['name'],
                    'exchange': info.get('exchange') or stock_info['exchange'],
                    'sector': info.get('sector', ''),
                    'industry': info.get('industry', ''),
                })
            except:
                results.append({
                    'symbol': query_upper,
                    'name': stock_info['name'],
                    'exchange': stock_info['exchange'],
                    'sector': '',
                    'industry': '',
                })
        
        # Partial matches
        for symbol, stock_info in common_stocks.items():
            if len(results) >= limit:
                break
            if query_upper in symbol or symbol in query_upper:
                if symbol not in [r['symbol'] for r in results]:
                    try:
                        ticker = yf.Ticker(symbol)
                        info = ticker.info
                        results.append({
                            'symbol': symbol,
                            'name': info.get('longName') or stock_info['name'],
                            'exchange': info.get('exchange') or stock_info['exchange'],
                            'sector': info.get('sector', ''),
                            'industry': info.get('industry', ''),
                        })
                    except:
                        results.append({
                            'symbol': symbol,
                            'name': stock_info['name'],
                            'exchange': stock_info['exchange'],
                            'sector': '',
                            'industry': '',
                        })
        
        return results[:limit]
    
    async def get_stock_info(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Get stock information"""
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info
            
            if not info or 'symbol' not in info:
                return None
            
            return {
                'symbol': info.get('symbol', symbol),
                'name': info.get('longName') or info.get('shortName', ''),
                'exchange': info.get('exchange', ''),
                'sector': info.get('sector'),
                'industry': info.get('industry'),
            }
        except Exception as e:
            print(f"Error fetching stock info for {symbol}: {e}")
            return None
    
    async def get_current_price(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Get current stock price"""
        try:
            ticker = yf.Ticker(symbol)
            data = ticker.history(period="1d", interval="1m")
            
            if data.empty:
                return None
            
            latest = data.iloc[-1]
            
            return {
                'price': float(latest['Close']),
                'volume': int(latest['Volume']),
                'timestamp': datetime.utcnow(),
                'open': float(latest['Open']),
                'high': float(latest['High']),
                'low': float(latest['Low']),
                'close': float(latest['Close']),
            }
        except Exception as e:
            print(f"Error fetching price for {symbol}: {e}")
            return None
    
    async def get_historical_data(
        self,
        symbol: str,
        period: str = "1mo",
        interval: str = "1d",
    ) -> Optional[list[Dict[str, Any]]]:
        """Get historical stock data"""
        try:
            ticker = yf.Ticker(symbol)
            data = ticker.history(period=period, interval=interval)
            
            if data.empty:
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
                    'volume': int(row['Volume']),
                })
            
            return result
        except Exception as e:
            print(f"Error fetching historical data for {symbol}: {e}")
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

