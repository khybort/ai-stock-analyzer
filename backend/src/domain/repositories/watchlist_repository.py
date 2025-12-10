"""Watchlist repository interface"""
from typing import List, Optional
from src.domain.entities.watchlist import Watchlist


class IWatchlistRepository:
    """Interface for watchlist repository"""
    
    async def create(self, watchlist: Watchlist) -> Watchlist:
        """Create a new watchlist entry"""
        raise NotImplementedError
    
    async def get_by_id(self, watchlist_id: int) -> Optional[Watchlist]:
        """Get watchlist by id"""
        raise NotImplementedError
    
    async def get_by_user_and_stock(
        self,
        user_id: int,
        stock_id: int,
    ) -> Optional[Watchlist]:
        """Get watchlist entry by user and stock"""
        raise NotImplementedError
    
    async def get_by_user_id(
        self,
        user_id: int,
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> List[Watchlist]:
        """Get all watchlist entries for a user"""
        raise NotImplementedError
    
    async def delete(self, watchlist_id: int) -> bool:
        """Delete a watchlist entry"""
        raise NotImplementedError
    
    async def delete_by_user_and_stock(
        self,
        user_id: int,
        stock_id: int,
    ) -> bool:
        """Delete watchlist entry by user and stock"""
        raise NotImplementedError
    
    async def exists(self, user_id: int, stock_id: int) -> bool:
        """Check if watchlist entry exists"""
        raise NotImplementedError
    
    async def count_by_user(self, user_id: int) -> int:
        """Count watchlist entries for a user"""
        raise NotImplementedError

