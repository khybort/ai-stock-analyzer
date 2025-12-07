"""Stock repository implementation"""
from typing import Optional, List
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, func, or_
from decimal import Decimal
from src.domain.entities.stock import Stock, StockPrice
from src.domain.repositories.stock_repository import IStockRepository
from src.domain.value_objects.symbol import Symbol
from src.domain.value_objects.time_range import TimeRange
from src.infrastructure.database.models.stock import StockModel, StockPriceModel


class StockRepository(IStockRepository):
    """Stock repository implementation"""
    
    def __init__(self, session: AsyncSession):
        self._session = session
    
    async def create(self, stock: Stock) -> Stock:
        """Create a new stock"""
        stock_model = StockModel(
            symbol=stock.symbol,
            name=stock.name,
            exchange=stock.exchange,
            sector=stock.sector,
            industry=stock.industry,
        )
        self._session.add(stock_model)
        await self._session.commit()
        await self._session.refresh(stock_model)
        return self._to_entity(stock_model)
    
    async def get_by_id(self, stock_id: int) -> Optional[Stock]:
        """Get stock by ID"""
        result = await self._session.execute(
            select(StockModel).where(StockModel.id == stock_id)
        )
        stock_model = result.scalar_one_or_none()
        return self._to_entity(stock_model) if stock_model else None
    
    async def get_by_symbol(
        self,
        symbol: Symbol,
        exchange: Optional[str] = None,
    ) -> Optional[Stock]:
        """Get stock by symbol"""
        query = select(StockModel).where(StockModel.symbol == symbol.value)
        if exchange:
            query = query.where(StockModel.exchange == exchange)
        
        result = await self._session.execute(query)
        stock_model = result.scalar_one_or_none()
        return self._to_entity(stock_model) if stock_model else None
    
    async def search(self, query: str, limit: int = 10) -> List[Stock]:
        """Search stocks by name or symbol"""
        search_term = f"%{query}%"
        result = await self._session.execute(
            select(StockModel)
            .where(
                or_(
                    StockModel.symbol.ilike(search_term),
                    StockModel.name.ilike(search_term),
                )
            )
            .limit(limit)
        )
        stock_models = result.scalars().all()
        return [self._to_entity(model) for model in stock_models]
    
    async def update(self, stock: Stock) -> Stock:
        """Update stock"""
        result = await self._session.execute(
            select(StockModel).where(StockModel.id == stock.id)
        )
        stock_model = result.scalar_one()
        
        stock_model.name = stock.name
        stock_model.exchange = stock.exchange
        stock_model.sector = stock.sector
        stock_model.industry = stock.industry
        
        await self._session.commit()
        await self._session.refresh(stock_model)
        return self._to_entity(stock_model)
    
    async def add_price(self, price: StockPrice) -> StockPrice:
        """Add stock price data"""
        price_model = StockPriceModel(
            stock_id=price.stock_id,
            price=float(price.price),
            volume=price.volume,
            timestamp=price.timestamp,
            open_price=float(price.open_price) if price.open_price else None,
            high_price=float(price.high_price) if price.high_price else None,
            low_price=float(price.low_price) if price.low_price else None,
            close_price=float(price.close_price) if price.close_price else None,
        )
        self._session.add(price_model)
        await self._session.commit()
        await self._session.refresh(price_model)
        return self._price_to_entity(price_model)
    
    async def get_latest_price(self, stock_id: int) -> Optional[StockPrice]:
        """Get latest price for stock"""
        result = await self._session.execute(
            select(StockPriceModel)
            .where(StockPriceModel.stock_id == stock_id)
            .order_by(desc(StockPriceModel.timestamp))
            .limit(1)
        )
        price_model = result.scalar_one_or_none()
        return self._price_to_entity(price_model) if price_model else None
    
    async def get_prices_in_range(
        self,
        stock_id: int,
        time_range: TimeRange,
    ) -> List[StockPrice]:
        """Get prices within time range"""
        result = await self._session.execute(
            select(StockPriceModel)
            .where(
                StockPriceModel.stock_id == stock_id,
                StockPriceModel.timestamp >= time_range.start,
                StockPriceModel.timestamp <= time_range.end,
            )
            .order_by(StockPriceModel.timestamp)
        )
        price_models = result.scalars().all()
        return [self._price_to_entity(model) for model in price_models]
    
    async def get_prices_by_timestamp(
        self,
        stock_id: int,
        start: datetime,
        end: datetime,
    ) -> List[StockPrice]:
        """Get prices between timestamps"""
        result = await self._session.execute(
            select(StockPriceModel)
            .where(
                StockPriceModel.stock_id == stock_id,
                StockPriceModel.timestamp >= start,
                StockPriceModel.timestamp <= end,
            )
            .order_by(StockPriceModel.timestamp)
        )
        price_models = result.scalars().all()
        return [self._price_to_entity(model) for model in price_models]
    
    @staticmethod
    def _to_entity(stock_model: Optional[StockModel]) -> Optional[Stock]:
        """Convert model to entity"""
        if not stock_model:
            return None
        
        return Stock(
            id=stock_model.id,
            symbol=stock_model.symbol,
            name=stock_model.name,
            exchange=stock_model.exchange,
            sector=stock_model.sector,
            industry=stock_model.industry,
            created_at=stock_model.created_at,
        )
    
    @staticmethod
    def _price_to_entity(price_model: Optional[StockPriceModel]) -> Optional[StockPrice]:
        """Convert price model to entity"""
        if not price_model:
            return None
        
        return StockPrice(
            stock_id=price_model.stock_id,
            price=Decimal(str(price_model.price)),
            volume=price_model.volume,
            timestamp=price_model.timestamp,
            open_price=Decimal(str(price_model.open_price)) if price_model.open_price else None,
            high_price=Decimal(str(price_model.high_price)) if price_model.high_price else None,
            low_price=Decimal(str(price_model.low_price)) if price_model.low_price else None,
            close_price=Decimal(str(price_model.close_price)) if price_model.close_price else None,
        )

