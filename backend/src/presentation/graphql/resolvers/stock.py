"""
GraphQL Stock Resolvers
"""
from decimal import Decimal
from typing import AsyncIterator, List, Optional

import strawberry
from strawberry.types import Info

from src.application.use_cases.fetch_stock_data_use_case import FetchStockDataUseCase
from src.infrastructure.cache.redis_cache import cache
from src.infrastructure.database.repositories.stock_repository import StockRepository
from src.infrastructure.external.stock_data_factory import get_stock_data_client
from src.presentation.graphql.middleware.auth import authenticate_graphql_request
from src.presentation.graphql.types.stock import StockPriceType, StockType


@strawberry.type
class StockResolver:
    """Stock GraphQL resolver"""

    @strawberry.field
    async def search_stocks(
        self,
        query: str,
        limit: Optional[int] = 10,
        info: Info = None,
    ) -> List[StockType]:
        """Search stocks"""
        current_user = await authenticate_graphql_request(info)
        if not current_user:
            raise ValueError("Authentication required")

        db = info.context["db"]
        use_case = FetchStockDataUseCase(StockRepository(db))
        stocks = await use_case.search_stocks(query, limit or 10)

        return [
            StockType(
                id=stock.id,
                symbol=stock.symbol,
                name=stock.name,
                exchange=stock.exchange,
                sector=stock.sector,
                industry=stock.industry,
                created_at=stock.created_at,
            )
            for stock in stocks
        ]

    @strawberry.field
    async def get_stock(
        self,
        symbol: str,
        info: Info = None,
    ) -> Optional[StockType]:
        """Get stock by symbol"""
        current_user = await authenticate_graphql_request(info)
        if not current_user:
            raise ValueError("Authentication required")

        db = info.context["db"]
        use_case = FetchStockDataUseCase(StockRepository(db))
        stock = await use_case.execute(symbol)

        if not stock:
            return None

        return StockType(
            id=stock.id,
            symbol=stock.symbol,
            name=stock.name,
            exchange=stock.exchange,
            sector=stock.sector,
            industry=stock.industry,
            created_at=stock.created_at,
        )

    @strawberry.field
    async def get_stock_price(
        self,
        symbol: str,
        info: Info = None,
    ) -> Optional[StockPriceType]:
        """Get current stock price"""
        current_user = await authenticate_graphql_request(info)
        if not current_user:
            raise ValueError("Authentication required")

        db = info.context["db"]

        # Check cache first
        cache_key = f"stock:{symbol}:price"
        cached_price = await cache.get(cache_key)

        if cached_price:
            return StockPriceType(
                stock_id=cached_price["stock_id"],
                price=Decimal(str(cached_price["price"])),
                volume=cached_price["volume"],
                timestamp=cached_price["timestamp"],
                open_price=Decimal(str(cached_price["open_price"]))
                if cached_price.get("open_price")
                else None,
                high_price=Decimal(str(cached_price["high_price"]))
                if cached_price.get("high_price")
                else None,
                low_price=Decimal(str(cached_price["low_price"]))
                if cached_price.get("low_price")
                else None,
                close_price=Decimal(str(cached_price["close_price"]))
                if cached_price.get("close_price")
                else None,
            )

        # Fetch from Yahoo Finance
        yahoo_client = get_stock_data_client()
        price_data = await yahoo_client.get_current_price(symbol)

        if not price_data:
            return None

        # Get or create stock
        use_case = FetchStockDataUseCase(StockRepository(db))
        stock = await use_case.execute(symbol)

        if not stock:
            info_data = await yahoo_client.get_stock_info(symbol)
            if info_data:
                stock = yahoo_client.to_stock_entity(symbol, info_data)
                stock_repo = StockRepository(db)
                stock = await stock_repo.create(stock)

        # Save price to database
        if stock and stock.id:
            price_entity = yahoo_client.to_stock_price_entity(stock.id, price_data)
            stock_repo = StockRepository(db)
            await stock_repo.add_price(price_entity)

        # Cache for 1 minute
        response_data = {
            "stock_id": stock.id if stock else 0,
            "price": float(price_data["price"]),
            "volume": price_data["volume"],
            "timestamp": price_data["timestamp"],
            "open_price": float(price_data.get("open", 0)) if price_data.get("open") else None,
            "high_price": float(price_data.get("high", 0)) if price_data.get("high") else None,
            "low_price": float(price_data.get("low", 0)) if price_data.get("low") else None,
            "close_price": float(price_data.get("close", 0)) if price_data.get("close") else None,
        }
        await cache.set(cache_key, response_data, ttl=60)

        return StockPriceType(
            stock_id=response_data["stock_id"],
            price=Decimal(str(response_data["price"])),
            volume=response_data["volume"],
            timestamp=response_data["timestamp"],
            open_price=Decimal(str(response_data["open_price"]))
            if response_data.get("open_price")
            else None,
            high_price=Decimal(str(response_data["high_price"]))
            if response_data.get("high_price")
            else None,
            low_price=Decimal(str(response_data["low_price"]))
            if response_data.get("low_price")
            else None,
            close_price=Decimal(str(response_data["close_price"]))
            if response_data.get("close_price")
            else None,
        )

    @strawberry.field
    async def get_stock_history(
        self,
        symbol: str,
        period: Optional[str] = "1mo",
        interval: Optional[str] = "1d",
        info: Info = None,
    ) -> List[StockPriceType]:
        """Get stock historical data"""
        current_user = await authenticate_graphql_request(info)
        if not current_user:
            raise ValueError("Authentication required")

        cache_key = f"stock:{symbol}:history:{period}:{interval}"
        cached_data = await cache.get(cache_key)

        if cached_data:
            return [
                StockPriceType(
                    stock_id=item["stock_id"],
                    price=Decimal(str(item["price"])),
                    volume=item["volume"],
                    timestamp=item["timestamp"],
                    open_price=Decimal(str(item["open_price"])) if item.get("open_price") else None,
                    high_price=Decimal(str(item["high_price"])) if item.get("high_price") else None,
                    low_price=Decimal(str(item["low_price"])) if item.get("low_price") else None,
                    close_price=Decimal(str(item["close_price"]))
                    if item.get("close_price")
                    else None,
                )
                for item in cached_data
            ]

        yahoo_client = get_stock_data_client()
        history = await yahoo_client.get_historical_data(symbol, period or "1mo", interval or "1d")

        if not history:
            return []

        # Cache for 5 minutes
        await cache.set(cache_key, history, ttl=300)

        return [
            StockPriceType(
                stock_id=item.get("stock_id", 0),
                price=Decimal(str(item["price"])),
                volume=item["volume"],
                timestamp=item["timestamp"],
                open_price=Decimal(str(item["open_price"])) if item.get("open_price") else None,
                high_price=Decimal(str(item["high_price"])) if item.get("high_price") else None,
                low_price=Decimal(str(item["low_price"])) if item.get("low_price") else None,
                close_price=Decimal(str(item["close_price"])) if item.get("close_price") else None,
            )
            for item in history
        ]

    @strawberry.field
    async def get_stock_detail(
        self,
        symbol: str,
        info: Info = None,
    ) -> Optional[StockType]:
        """Get comprehensive stock detail with price, analysis, and recommendations"""
        current_user = await authenticate_graphql_request(info)
        if not current_user:
            raise ValueError("Authentication required")

        db = info.context["db"]
        use_case = FetchStockDataUseCase(StockRepository(db))
        stock = await use_case.execute(symbol)

        if not stock:
            return None

        # Get current price
        current_price = await self.get_stock_price(symbol, info)

        # Get price history
        price_history = await self.get_stock_history(symbol, "1mo", "1d", info)

        return StockType(
            id=stock.id,
            symbol=stock.symbol,
            name=stock.name,
            exchange=stock.exchange,
            sector=stock.sector,
            industry=stock.industry,
            created_at=stock.created_at,
            current_price=current_price,
            price_history=price_history[:30] if price_history else None,  # Last 30 days
        )

    @strawberry.subscription
    async def subscribe_stock_price(
        self,
        symbol: str,
        info: Info = None,
    ) -> AsyncIterator[StockPriceType]:
        """Subscribe to stock price updates"""
        # This will be implemented with WebSocket/SSE
        # For now, return a placeholder
        yield None
