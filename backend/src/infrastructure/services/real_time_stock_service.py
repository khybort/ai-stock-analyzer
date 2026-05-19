"""Real-time stock data service"""
from typing import List, Dict, Any, Set
from datetime import datetime, timedelta
import asyncio
from src.infrastructure.external.stock_data_factory import get_stock_data_client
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
        self._yahoo_client = get_stock_data_client()
        self._tracked_symbols: Set[str] = set()
        self._update_interval = 20  # 20 seconds for more frequent updates
        self._running = False
        self._max_tracked = 150  # Increased limit for more stocks
        self._update_lock = asyncio.Lock()  # Prevent concurrent updates
        self._last_update_time: Dict[str, datetime] = {}  # Track last update per symbol
    
    async def start_tracking(self, symbols: List[str]):
        """Start tracking symbols for real-time updates"""
        # Limit tracked symbols to prevent overload
        new_symbols = [s for s in symbols if s not in self._tracked_symbols]
        if len(self._tracked_symbols) + len(new_symbols) > self._max_tracked:
            # Keep most recently added symbols
            remaining_slots = self._max_tracked - len(self._tracked_symbols)
            new_symbols = new_symbols[:remaining_slots]
        
        self._tracked_symbols.update(new_symbols)
        logger.info(f"Tracking {len(self._tracked_symbols)} symbols (added {len(new_symbols)} new)")
        
        if not self._running and self._tracked_symbols:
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
        """Update prices for all tracked symbols - optimized with smart batching and prioritization"""
        async with self._update_lock:  # Prevent concurrent updates
            async with AsyncSessionLocal() as session:
                stock_repo = StockRepository(session)
                
                # Prioritize symbols: update recently active ones more frequently
                now = datetime.utcnow()
                symbols_list = list(self._tracked_symbols)
                
                # Sort by last update time (oldest first) for fair distribution
                symbols_list.sort(key=lambda s: self._last_update_time.get(s, datetime.min))
                
                # Batch updates for better performance
                batch_size = 15  # Increased batch size
                
                for i in range(0, len(symbols_list), batch_size):
                    batch = symbols_list[i:i + batch_size]
                    tasks = [self._update_stock_price(symbol, stock_repo) for symbol in batch]
                    results = await asyncio.gather(*tasks, return_exceptions=True)
                    
                    # Update last update time and log errors
                    for symbol, result in zip(batch, results):
                        if isinstance(result, Exception):
                            logger.error(f"Error updating {symbol}: {result}")
                        else:
                            self._last_update_time[symbol] = now
                    
                    # Smaller delay between batches for faster updates
                    if i + batch_size < len(symbols_list):
                        await asyncio.sleep(0.3)
    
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
        
        # Publish to Kafka (non-blocking)
        try:
            kafka_producer.publish_stock_update(symbol, price_data)
        except Exception as e:
            logger.warning(f"Failed to publish to Kafka for {symbol}: {e}")
        
        # Send via WebSocket (non-blocking)
        try:
            await manager.send_stock_update(symbol, response_data)
        except Exception as e:
            logger.warning(f"Failed to send WebSocket update for {symbol}: {e}")
        
        # Update portfolio snapshots for users holding this stock (non-blocking)
        try:
            await self._update_portfolio_snapshots(symbol, price_data["price"])
        except Exception as e:
            logger.warning(f"Failed to update portfolio snapshots for {symbol}: {e}")
        
        logger.debug(f"Updated price for {symbol}: ${price_data['price']}")
    
    async def _update_portfolio_snapshots(self, symbol: str, current_price: float):
        """Update portfolio snapshots for users holding this stock"""
        async with AsyncSessionLocal() as session:
            from src.infrastructure.database.models.wallet import PositionModel, PortfolioSnapshotModel
            from sqlalchemy import select, func, and_
            from datetime import datetime, date
            
            # Find all users with positions in this stock
            result = await session.execute(
                select(PositionModel.user_id, PositionModel.shares, PositionModel.average_cost)
                .where(PositionModel.stock_symbol == symbol)
            )
            positions = result.all()
            
            if not positions:
                return
            
            # Update snapshots for each user
            for user_id, shares, avg_cost in positions:
                # Calculate new position value
                from decimal import Decimal
                position_value = Decimal(str(shares)) * Decimal(str(current_price))
                
                # Get user's wallet and all positions
                from src.infrastructure.database.models.wallet import WalletModel
                wallet_result = await session.execute(
                    select(WalletModel).where(WalletModel.user_id == user_id)
                )
                wallet = wallet_result.scalar_one_or_none()
                
                if not wallet:
                    continue
                
                # Get all positions for this user
                all_positions_result = await session.execute(
                    select(PositionModel).where(PositionModel.user_id == user_id)
                )
                all_positions = all_positions_result.scalars().all()
                
                # Calculate total positions value
                total_positions_value = Decimal("0")
                for pos in all_positions:
                    if pos.stock_symbol == symbol:
                        total_positions_value += position_value
                    else:
                        # Get price for other stocks (use cached or fetch)
                        other_price_data = await self._yahoo_client.get_current_price(pos.stock_symbol)
                        if other_price_data:
                            other_price = Decimal(str(other_price_data["price"]))
                            total_positions_value += pos.shares * other_price
                
                total_value = wallet.balance + total_positions_value
                
                # Update or create today's snapshot
                today = date.today()
                snapshot_result = await session.execute(
                    select(PortfolioSnapshotModel).where(
                        and_(
                            PortfolioSnapshotModel.user_id == user_id,
                            func.date(PortfolioSnapshotModel.date) == today
                        )
                    )
                )
                snapshot = snapshot_result.scalar_one_or_none()
                
                if snapshot:
                    snapshot.total_value = total_value
                    snapshot.positions_value = total_positions_value
                    snapshot.cash_balance = wallet.balance
                else:
                    snapshot = PortfolioSnapshotModel(
                        user_id=user_id,
                        date=datetime.utcnow(),
                        total_value=total_value,
                        cash_balance=wallet.balance,
                        positions_value=total_positions_value,
                    )
                    session.add(snapshot)
                
                await session.commit()
    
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

