"""Real-time stock data service"""
from typing import List, Dict, Any, Set
from datetime import datetime, timedelta
import asyncio
from src.infrastructure.external.yahoo_finance import YahooFinanceClient
from src.infrastructure.database.repositories.stock_repository import StockRepository
from src.infrastructure.cache.redis_cache import cache
from src.infrastructure.messaging.kafka_producer import kafka_producer
from src.infrastructure.database.base import AsyncSessionLocal, get_db
from src.presentation.websocket.manager import manager
import logging

logger = logging.getLogger(__name__)


class RealTimeStockService:
    """Service for real-time stock data updates"""
    
    def __init__(self):
        self._yahoo_client = YahooFinanceClient()
        self._tracked_symbols: Set[str] = set()
        self._update_interval = 60  # 1 minute
        self._running = False
    
    async def start_tracking(self, symbols: List[str]):
        """Start tracking symbols for real-time updates"""
        self._tracked_symbols.update(symbols)
        if not self._running:
            self._running = True
            asyncio.create_task(self._update_loop())
    
    async def stop_tracking(self, symbol: str):
        """Stop tracking a symbol"""
        self._tracked_symbols.discard(symbol)
    
    async def _update_loop(self):
        """Main update loop"""
        while self._running and self._tracked_symbols:
            try:
                await self._update_all_prices()
                await asyncio.sleep(self._update_interval)
            except Exception as e:
                logger.error(f"Error in stock update loop: {e}")
                await asyncio.sleep(10)  # Wait before retry
    
    async def _update_all_prices(self):
        """Update prices for all tracked symbols"""
        async with AsyncSessionLocal() as session:
            stock_repo = StockRepository(session)
            
            for symbol in list(self._tracked_symbols):
                try:
                    await self._update_stock_price(symbol, stock_repo)
                except Exception as e:
                    logger.error(f"Error updating {symbol}: {e}")
    
    async def _update_stock_price(self, symbol: str, stock_repo: StockRepository):
        """Update price for a single stock"""
        # Fetch from Yahoo Finance
        price_data = await self._yahoo_client.get_current_price(symbol)
        if not price_data:
            return
        
        # Get or create stock
        from src.domain.value_objects.symbol import Symbol
        symbol_obj = Symbol(symbol)
        stock = await stock_repo.get_by_symbol(symbol_obj)
        
        if not stock:
            # Create stock
            info = await self._yahoo_client.get_stock_info(symbol)
            if info:
                stock = self._yahoo_client.to_stock_entity(symbol, info)
                stock = await stock_repo.create(stock)
            else:
                return
        
        if not stock or not stock.id:
            return
        
        # Save price to database
        price_entity = self._yahoo_client.to_stock_price_entity(stock.id, price_data)
        await stock_repo.add_price(price_entity)
        
        # Update cache
        cache_key = f"stock:{symbol}:price"
        response_data = {
            "stock_id": stock.id,
            "price": price_data["price"],
            "volume": price_data["volume"],
            "timestamp": price_data["timestamp"].isoformat(),
            "open_price": price_data.get("open"),
            "high_price": price_data.get("high"),
            "low_price": price_data.get("low"),
            "close_price": price_data.get("close"),
        }
        await cache.set(cache_key, response_data, ttl=60)
        
        # Publish to Kafka
        kafka_producer.publish_stock_update(symbol, price_data)
        
        # Send via WebSocket
        await manager.send_stock_update(symbol, response_data)
        
        logger.info(f"Updated price for {symbol}: ${price_data['price']}")
    
    async def get_real_time_data(self, symbols: List[str]) -> Dict[str, Any]:
        """Get real-time data for symbols"""
        result = {}
        
        for symbol in symbols:
            cache_key = f"stock:{symbol}:price"
            cached = await cache.get(cache_key)
            
            if cached:
                result[symbol] = cached
            else:
                # Fetch fresh
                price_data = await self._yahoo_client.get_current_price(symbol)
                if price_data:
                    result[symbol] = {
                        "price": price_data["price"],
                        "volume": price_data["volume"],
                        "timestamp": price_data["timestamp"].isoformat(),
                    }
        
        return result
    
    def stop(self):
        """Stop the service"""
        self._running = False


# Global service instance
real_time_stock_service = RealTimeStockService()

