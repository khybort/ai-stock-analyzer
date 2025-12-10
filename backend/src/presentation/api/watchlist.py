"""Watchlist endpoints"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from pydantic import BaseModel
from src.infrastructure.database.base import get_db
from src.infrastructure.database.repositories.watchlist_repository import WatchlistRepository
from src.infrastructure.database.repositories.stock_repository import StockRepository
from src.domain.entities.watchlist import Watchlist
from src.presentation.middleware.auth import get_current_user

router = APIRouter(prefix="/watchlist", tags=["Watchlist"])


class WatchlistResponse(BaseModel):
    id: int
    user_id: int
    stock_id: int
    stock_symbol: Optional[str] = None
    stock_name: Optional[str] = None
    created_at: str

    class Config:
        from_attributes = True


class AddToWatchlistRequest(BaseModel):
    stock_id: int


@router.post("", response_model=WatchlistResponse, status_code=status.HTTP_201_CREATED)
async def add_to_watchlist(
    request: AddToWatchlistRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Add a stock to user's watchlist"""
    user_id = current_user["user_id"]
    watchlist_repo = WatchlistRepository(db)
    stock_repo = StockRepository(db)
    
    # Verify stock exists
    stock = await stock_repo.get_by_id(request.stock_id)
    if not stock:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Stock with id {request.stock_id} not found"
        )
    
    # Check if already in watchlist
    existing = await watchlist_repo.get_by_user_and_stock(user_id, request.stock_id)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Stock is already in watchlist"
        )
    
    # Create watchlist entry
    watchlist = Watchlist(
        id=None,
        user_id=user_id,
        stock_id=request.stock_id,
    )
    
    created = await watchlist_repo.create(watchlist)
    await db.commit()
    
    return WatchlistResponse(
        id=created.id,
        user_id=created.user_id,
        stock_id=created.stock_id,
        stock_symbol=stock.symbol,
        stock_name=stock.name,
        created_at=created.created_at.isoformat(),
    )


@router.delete("/{stock_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_from_watchlist(
    stock_id: int,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Remove a stock from user's watchlist"""
    user_id = current_user["user_id"]
    watchlist_repo = WatchlistRepository(db)
    
    # Check if exists
    watchlist = await watchlist_repo.get_by_user_and_stock(user_id, stock_id)
    if not watchlist:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Stock not found in watchlist"
        )
    
    # Delete
    await watchlist_repo.delete(watchlist.id)
    await db.commit()
    
    return None


@router.get("", response_model=List[WatchlistResponse])
async def get_watchlist(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get user's watchlist"""
    user_id = current_user["user_id"]
    watchlist_repo = WatchlistRepository(db)
    stock_repo = StockRepository(db)
    
    watchlist_entries = await watchlist_repo.get_by_user_id(user_id, limit, offset)
    
    # Enrich with stock information
    result = []
    for entry in watchlist_entries:
        stock = await stock_repo.get_by_id(entry.stock_id)
        result.append(WatchlistResponse(
            id=entry.id,
            user_id=entry.user_id,
            stock_id=entry.stock_id,
            stock_symbol=stock.symbol if stock else None,
            stock_name=stock.name if stock else None,
            created_at=entry.created_at.isoformat(),
        ))
    
    return result


@router.get("/check/{stock_id}")
async def check_watchlist(
    stock_id: int,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Check if a stock is in user's watchlist"""
    user_id = current_user["user_id"]
    watchlist_repo = WatchlistRepository(db)
    
    exists = await watchlist_repo.exists(user_id, stock_id)
    
    return {
        "stock_id": stock_id,
        "in_watchlist": exists
    }


@router.get("/count")
async def get_watchlist_count(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get count of stocks in user's watchlist"""
    user_id = current_user["user_id"]
    watchlist_repo = WatchlistRepository(db)
    
    count = await watchlist_repo.count_by_user(user_id)
    
    return {
        "count": count
    }

