"""Watchlist repository implementation"""
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete, func
from src.domain.entities.watchlist import Watchlist
from src.domain.repositories.watchlist_repository import IWatchlistRepository
from src.infrastructure.database.models.watchlist import WatchlistModel


class WatchlistRepository(IWatchlistRepository):
    """Watchlist repository implementation"""
    
    def __init__(self, session: AsyncSession):
        self._session = session
    
    async def create(self, watchlist: Watchlist) -> Watchlist:
        """Create a new watchlist entry"""
        model = WatchlistModel(
            user_id=watchlist.user_id,
            stock_id=watchlist.stock_id,
            created_at=watchlist.created_at,
        )
        self._session.add(model)
        await self._session.flush()
        await self._session.refresh(model)
        
        return Watchlist(
            id=model.id,
            user_id=model.user_id,
            stock_id=model.stock_id,
            created_at=model.created_at,
        )
    
    async def get_by_id(self, watchlist_id: int) -> Optional[Watchlist]:
        """Get watchlist by id"""
        result = await self._session.execute(
            select(WatchlistModel).where(WatchlistModel.id == watchlist_id)
        )
        model = result.scalar_one_or_none()
        
        if not model:
            return None
        
        return Watchlist(
            id=model.id,
            user_id=model.user_id,
            stock_id=model.stock_id,
            created_at=model.created_at,
        )
    
    async def get_by_user_and_stock(
        self,
        user_id: int,
        stock_id: int,
    ) -> Optional[Watchlist]:
        """Get watchlist entry by user and stock"""
        result = await self._session.execute(
            select(WatchlistModel).where(
                WatchlistModel.user_id == user_id,
                WatchlistModel.stock_id == stock_id,
            )
        )
        model = result.scalar_one_or_none()
        
        if not model:
            return None
        
        return Watchlist(
            id=model.id,
            user_id=model.user_id,
            stock_id=model.stock_id,
            created_at=model.created_at,
        )
    
    async def get_by_user_id(
        self,
        user_id: int,
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> List[Watchlist]:
        """Get all watchlist entries for a user"""
        query = select(WatchlistModel).where(
            WatchlistModel.user_id == user_id
        ).order_by(WatchlistModel.created_at.desc())
        
        if limit:
            query = query.limit(limit)
        if offset:
            query = query.offset(offset)
        
        result = await self._session.execute(query)
        models = result.scalars().all()
        
        return [
            Watchlist(
                id=model.id,
                user_id=model.user_id,
                stock_id=model.stock_id,
                created_at=model.created_at,
            )
            for model in models
        ]
    
    async def delete(self, watchlist_id: int) -> bool:
        """Delete a watchlist entry"""
        result = await self._session.execute(
            delete(WatchlistModel).where(WatchlistModel.id == watchlist_id)
        )
        await self._session.flush()
        return result.rowcount > 0
    
    async def delete_by_user_and_stock(
        self,
        user_id: int,
        stock_id: int,
    ) -> bool:
        """Delete watchlist entry by user and stock"""
        result = await self._session.execute(
            delete(WatchlistModel).where(
                WatchlistModel.user_id == user_id,
                WatchlistModel.stock_id == stock_id,
            )
        )
        await self._session.flush()
        return result.rowcount > 0
    
    async def exists(self, user_id: int, stock_id: int) -> bool:
        """Check if watchlist entry exists"""
        result = await self._session.execute(
            select(func.count(WatchlistModel.id)).where(
                WatchlistModel.user_id == user_id,
                WatchlistModel.stock_id == stock_id,
            )
        )
        count = result.scalar()
        return count > 0
    
    async def count_by_user(self, user_id: int) -> int:
        """Count watchlist entries for a user"""
        result = await self._session.execute(
            select(func.count(WatchlistModel.id)).where(
                WatchlistModel.user_id == user_id
            )
        )
        return result.scalar() or 0

