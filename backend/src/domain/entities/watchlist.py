"""Watchlist entity"""
from datetime import datetime
from typing import Optional


class Watchlist:
    """Watchlist domain entity - User's favorite stocks to track"""
    
    def __init__(
        self,
        id: Optional[int],
        user_id: int,
        stock_id: int,
        created_at: Optional[datetime] = None,
    ):
        self.id = id
        self.user_id = user_id
        self.stock_id = stock_id
        self.created_at = created_at or datetime.utcnow()
    
    def __eq__(self, other):
        if not isinstance(other, Watchlist):
            return False
        return self.user_id == other.user_id and self.stock_id == other.stock_id
    
    def __hash__(self):
        return hash((self.user_id, self.stock_id))

