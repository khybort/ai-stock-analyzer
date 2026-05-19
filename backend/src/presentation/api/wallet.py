"""
Wallet & Trading API endpoints
Paper trading with virtual money
Weekly deposit limits for users, unlimited for admins
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field, field_validator
from decimal import Decimal
from datetime import datetime, timedelta
from typing import Optional, List
import uuid

from src.infrastructure.database.base import get_db
from src.presentation.middleware.auth import get_current_user
from src.infrastructure.database.models.wallet import (
    WalletModel, TransactionModel, PositionModel, PortfolioSnapshotModel
)
from src.infrastructure.database.models.stock import StockModel
from src.infrastructure.database.models.user import UserModel
from src.domain.entities.wallet import TransactionType, TransactionStatus
from src.domain.entities.user import UserRole
from src.infrastructure.external.stock_data_factory import get_stock_data_client
from sqlalchemy import select, func, and_

router = APIRouter(prefix="/wallet", tags=["Wallet & Trading"])

# Constants
WEEKLY_DEPOSIT_LIMIT = Decimal("10000.00")  # $10,000 weekly limit for regular users


# Helper function to check if user is admin
async def is_user_admin(db: AsyncSession, user_id: int) -> bool:
    result = await db.execute(select(UserModel).where(UserModel.id == user_id))
    user = result.scalar_one_or_none()
    return user and user.role == UserRole.ADMIN


# Helper function to get weekly deposit amount
async def get_weekly_deposits(db: AsyncSession, user_id: int) -> Decimal:
    """Get total deposits in the last 7 days"""
    week_ago = datetime.utcnow() - timedelta(days=7)
    result = await db.execute(
        select(func.coalesce(func.sum(TransactionModel.amount), 0))
        .where(
            and_(
                TransactionModel.user_id == user_id,
                TransactionModel.transaction_type == TransactionType.DEPOSIT,
                TransactionModel.created_at >= week_ago
            )
        )
    )
    return Decimal(str(result.scalar() or 0))


# Request/Response Models
class DepositRequest(BaseModel):
    amount: Decimal = Field(..., gt=0, le=1000000, description="Amount to deposit (max 1M)")


class TradeRequest(BaseModel):
    stock_symbol: str = Field(..., min_length=1, max_length=10)
    shares: Decimal = Field(..., gt=0)
    order_type: str = Field(default="market", pattern="^(market|limit)$")
    limit_price: Optional[Decimal] = None
    
    @field_validator('shares', mode='before')
    @classmethod
    def parse_shares(cls, v):
        if isinstance(v, (int, float)):
            return Decimal(str(v))
        if isinstance(v, str):
            return Decimal(v)
        return v


class WalletResponse(BaseModel):
    id: int
    balance: Decimal
    total_deposited: Decimal
    total_withdrawn: Decimal
    created_at: datetime
    weekly_deposit_used: Optional[Decimal] = None
    weekly_deposit_remaining: Optional[Decimal] = None
    is_admin: bool = False


class TransactionResponse(BaseModel):
    id: int
    transaction_type: str
    amount: Decimal
    stock_symbol: Optional[str]
    shares: Optional[Decimal]
    price_per_share: Optional[Decimal]
    status: str
    description: Optional[str]
    created_at: datetime


class PositionResponse(BaseModel):
    id: int
    stock_symbol: str
    stock_name: str
    shares: Decimal
    average_cost: Decimal
    current_price: Optional[Decimal]
    current_value: Optional[Decimal]
    unrealized_pnl: Optional[Decimal]
    unrealized_pnl_percent: Optional[Decimal]
    updated_at: datetime


class PortfolioSummaryResponse(BaseModel):
    total_value: Decimal
    cash_balance: Decimal
    positions_value: Decimal
    total_pnl: Decimal
    total_pnl_percent: Decimal
    daily_pnl: Decimal
    daily_pnl_percent: Decimal
    weekly_pnl: Decimal
    weekly_pnl_percent: Decimal
    monthly_pnl: Optional[Decimal] = None
    monthly_pnl_percent: Optional[Decimal] = None
    quarterly_pnl: Optional[Decimal] = None
    quarterly_pnl_percent: Optional[Decimal] = None
    positions_count: int
    winning_positions: int
    losing_positions: int
    best_performer: Optional[str] = None
    worst_performer: Optional[str] = None
    best_performer_pnl_percent: Optional[Decimal] = None
    worst_performer_pnl_percent: Optional[Decimal] = None


class TradeResponse(BaseModel):
    success: bool
    transaction_id: int
    message: str
    executed_price: Decimal
    total_amount: Decimal
    new_balance: Decimal


# Helper function to get or create wallet
async def get_or_create_wallet(db: AsyncSession, user_id: int) -> WalletModel:
    result = await db.execute(
        select(WalletModel).where(WalletModel.user_id == user_id)
    )
    wallet = result.scalar_one_or_none()
    
    if not wallet:
        wallet = WalletModel(
            user_id=user_id,
            balance=Decimal("100000.00"),  # Start with $100k virtual money
            total_deposited=Decimal("100000.00")
        )
        db.add(wallet)
        await db.commit()
        await db.refresh(wallet)
    
    return wallet


# Endpoints
@router.get("", response_model=WalletResponse)
async def get_wallet(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user's wallet with weekly deposit info"""
    user_id = current_user["user_id"]
    wallet = await get_or_create_wallet(db, user_id)

    # Check if admin
    admin = await is_user_admin(db, user_id)

    # Get weekly deposit info (not for admins)
    weekly_used = Decimal("0")
    weekly_remaining = None
    if not admin:
        weekly_used = await get_weekly_deposits(db, user_id)
        weekly_remaining = max(Decimal("0"), WEEKLY_DEPOSIT_LIMIT - weekly_used)

    return WalletResponse(
        id=wallet.id,
        balance=wallet.balance,
        total_deposited=wallet.total_deposited,
        total_withdrawn=wallet.total_withdrawn,
        created_at=wallet.created_at,
        weekly_deposit_used=weekly_used,
        weekly_deposit_remaining=weekly_remaining,
        is_admin=admin
    )


@router.post("/deposit", response_model=WalletResponse)
async def deposit(
    request: DepositRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Deposit virtual money into wallet (weekly limit: $10k for users, unlimited for admins)"""
    user_id = current_user["user_id"]
    wallet = await get_or_create_wallet(db, user_id)

    # Check if admin
    admin = await is_user_admin(db, user_id)

    # Enforce weekly limit for non-admins
    if not admin:
        weekly_used = await get_weekly_deposits(db, user_id)
        weekly_remaining = WEEKLY_DEPOSIT_LIMIT - weekly_used

        if request.amount > weekly_remaining:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Weekly deposit limit exceeded. You can deposit up to ${weekly_remaining:.2f} this week (limit: ${WEEKLY_DEPOSIT_LIMIT})"
            )

    # Update wallet
    wallet.balance += request.amount
    wallet.total_deposited += request.amount

    # Create transaction
    transaction = TransactionModel(
        wallet_id=wallet.id,
        user_id=user_id,
        transaction_type=TransactionType.DEPOSIT,
        amount=request.amount,
        status=TransactionStatus.COMPLETED,
        description=f"Deposited ${request.amount}",
        reference_id=str(uuid.uuid4())
    )
    db.add(transaction)

    await db.commit()
    await db.refresh(wallet)

    # Get updated weekly info
    weekly_used = await get_weekly_deposits(db, user_id) if not admin else Decimal("0")
    weekly_remaining = max(Decimal("0"), WEEKLY_DEPOSIT_LIMIT - weekly_used) if not admin else None

    return WalletResponse(
        id=wallet.id,
        balance=wallet.balance,
        total_deposited=wallet.total_deposited,
        total_withdrawn=wallet.total_withdrawn,
        created_at=wallet.created_at,
        weekly_deposit_used=weekly_used,
        weekly_deposit_remaining=weekly_remaining,
        is_admin=admin
    )


@router.post("/buy", response_model=TradeResponse)
async def buy_stock(
    request: TradeRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Buy stock with virtual money"""
    user_id = current_user["user_id"]
    wallet = await get_or_create_wallet(db, user_id)
    
    # Get current stock price
    yahoo_client = get_stock_data_client()
    price_data = await yahoo_client.get_current_price(request.stock_symbol)
    
    if not price_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Could not get price for {request.stock_symbol}"
        )
    
    current_price = Decimal(str(price_data["price"]))
    total_cost = current_price * request.shares
    
    # Check balance
    if wallet.balance < total_cost:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Insufficient balance. Need ${total_cost}, have ${wallet.balance}"
        )
    
    # Get or create stock in database
    result = await db.execute(
        select(StockModel).where(StockModel.symbol == request.stock_symbol.upper())
    )
    stock = result.scalar_one_or_none()
    
    if not stock:
        # Create stock
        stock_info = await yahoo_client.get_stock_info(request.stock_symbol)
        stock = StockModel(
            symbol=request.stock_symbol.upper(),
            name=stock_info.get("name", request.stock_symbol) if stock_info else request.stock_symbol,
            exchange=stock_info.get("exchange", "") if stock_info else ""
        )
        db.add(stock)
        await db.flush()
    
    # Update wallet
    wallet.balance -= total_cost
    
    # Create transaction
    transaction = TransactionModel(
        wallet_id=wallet.id,
        user_id=user_id,
        transaction_type=TransactionType.BUY,
        amount=total_cost,
        stock_id=stock.id,
        stock_symbol=stock.symbol,
        shares=request.shares,
        price_per_share=current_price,
        status=TransactionStatus.COMPLETED,
        description=f"Bought {request.shares} shares of {stock.symbol} at ${current_price}",
        reference_id=str(uuid.uuid4())
    )
    db.add(transaction)
    
    # Update or create position
    result = await db.execute(
        select(PositionModel).where(
            and_(PositionModel.user_id == user_id, PositionModel.stock_id == stock.id)
        )
    )
    position = result.scalar_one_or_none()
    
    if position:
        # Update existing position with weighted average cost
        total_shares = position.shares + request.shares
        total_cost_basis = (position.shares * position.average_cost) + (request.shares * current_price)
        position.average_cost = total_cost_basis / total_shares
        position.shares = total_shares
    else:
        # Create new position
        position = PositionModel(
            user_id=user_id,
            stock_id=stock.id,
            stock_symbol=stock.symbol,
            stock_name=stock.name,
            shares=request.shares,
            average_cost=current_price
        )
        db.add(position)
    
    await db.commit()
    await db.refresh(wallet)
    
    return TradeResponse(
        success=True,
        transaction_id=transaction.id,
        message=f"Successfully bought {request.shares} shares of {stock.symbol}",
        executed_price=current_price,
        total_amount=total_cost,
        new_balance=wallet.balance
    )


@router.post("/sell", response_model=TradeResponse)
async def sell_stock(
    request: TradeRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Sell stock"""
    user_id = current_user["user_id"]
    wallet = await get_or_create_wallet(db, user_id)
    
    # Check if user has the position
    result = await db.execute(
        select(PositionModel).where(
            and_(
                PositionModel.user_id == user_id,
                PositionModel.stock_symbol == request.stock_symbol.upper()
            )
        )
    )
    position = result.scalar_one_or_none()
    
    if not position:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"You don't own any {request.stock_symbol}"
        )
    
    if position.shares < request.shares:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Not enough shares. You own {position.shares}, trying to sell {request.shares}"
        )
    
    # Get current price
    yahoo_client = get_stock_data_client()
    price_data = await yahoo_client.get_current_price(request.stock_symbol)
    
    if not price_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Could not get price for {request.stock_symbol}"
        )
    
    current_price = Decimal(str(price_data["price"]))
    total_proceeds = current_price * request.shares
    
    # Update wallet
    wallet.balance += total_proceeds
    
    # Create transaction
    transaction = TransactionModel(
        wallet_id=wallet.id,
        user_id=user_id,
        transaction_type=TransactionType.SELL,
        amount=total_proceeds,
        stock_id=position.stock_id,
        stock_symbol=position.stock_symbol,
        shares=request.shares,
        price_per_share=current_price,
        status=TransactionStatus.COMPLETED,
        description=f"Sold {request.shares} shares of {position.stock_symbol} at ${current_price}",
        reference_id=str(uuid.uuid4())
    )
    db.add(transaction)
    
    # Update position
    position.shares -= request.shares
    
    # Delete position if no shares left
    if position.shares <= 0:
        await db.delete(position)
    
    await db.commit()
    await db.refresh(wallet)
    
    return TradeResponse(
        success=True,
        transaction_id=transaction.id,
        message=f"Successfully sold {request.shares} shares of {position.stock_symbol}",
        executed_price=current_price,
        total_amount=total_proceeds,
        new_balance=wallet.balance
    )


@router.get("/positions", response_model=List[PositionResponse])
async def get_positions(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all positions with current prices"""
    user_id = current_user["user_id"]
    
    result = await db.execute(
        select(PositionModel).where(PositionModel.user_id == user_id)
    )
    positions = result.scalars().all()
    
    yahoo_client = get_stock_data_client()
    responses = []
    
    for pos in positions:
        # Get current price
        price_data = await yahoo_client.get_current_price(pos.stock_symbol)
        current_price = Decimal(str(price_data["price"])) if price_data else None
        
        current_value = None
        unrealized_pnl = None
        unrealized_pnl_percent = None
        
        if current_price:
            current_value = pos.shares * current_price
            cost_basis = pos.shares * pos.average_cost
            unrealized_pnl = current_value - cost_basis
            if cost_basis > 0:
                unrealized_pnl_percent = (unrealized_pnl / cost_basis) * 100
        
        responses.append(PositionResponse(
            id=pos.id,
            stock_symbol=pos.stock_symbol,
            stock_name=pos.stock_name,
            shares=pos.shares,
            average_cost=pos.average_cost,
            current_price=current_price,
            current_value=current_value,
            unrealized_pnl=unrealized_pnl,
            unrealized_pnl_percent=unrealized_pnl_percent,
            updated_at=pos.updated_at
        ))
    
    return responses


@router.get("/transactions", response_model=List[TransactionResponse])
async def get_transactions(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    transaction_type: Optional[str] = None,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get transaction history"""
    user_id = current_user["user_id"]
    
    query = select(TransactionModel).where(TransactionModel.user_id == user_id)
    
    if transaction_type:
        query = query.where(TransactionModel.transaction_type == transaction_type)
    
    query = query.order_by(TransactionModel.created_at.desc()).limit(limit).offset(offset)
    
    result = await db.execute(query)
    transactions = result.scalars().all()
    
    return [
        TransactionResponse(
            id=t.id,
            transaction_type=t.transaction_type.value,
            amount=t.amount,
            stock_symbol=t.stock_symbol,
            shares=t.shares,
            price_per_share=t.price_per_share,
            status=t.status.value,
            description=t.description,
            created_at=t.created_at
        )
        for t in transactions
    ]


@router.get("/portfolio/summary", response_model=PortfolioSummaryResponse)
async def get_portfolio_summary(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get portfolio summary with P&L calculations"""
    user_id = current_user["user_id"]
    wallet = await get_or_create_wallet(db, user_id)
    
    # Get positions
    result = await db.execute(
        select(PositionModel).where(PositionModel.user_id == user_id)
    )
    positions = result.scalars().all()
    
    yahoo_client = get_stock_data_client()
    
    positions_value = Decimal("0")
    total_cost = Decimal("0")
    winning = 0
    losing = 0
    
    for pos in positions:
        price_data = await yahoo_client.get_current_price(pos.stock_symbol)
        if price_data:
            current_price = Decimal(str(price_data["price"]))
            pos_value = pos.shares * current_price
            pos_cost = pos.shares * pos.average_cost
            positions_value += pos_value
            total_cost += pos_cost
            
            if pos_value > pos_cost:
                winning += 1
            else:
                losing += 1
    
    total_value = wallet.balance + positions_value
    total_pnl = positions_value - total_cost
    total_pnl_percent = (total_pnl / total_cost * 100) if total_cost > 0 else Decimal("0")
    
    # Calculate best and worst performers
    best_performer = None
    worst_performer = None
    best_pnl_percent = Decimal("-999")
    worst_pnl_percent = Decimal("999")
    
    position_performances = []
    for pos in positions:
        price_data = await yahoo_client.get_current_price(pos.stock_symbol)
        if price_data:
            current_price = Decimal(str(price_data["price"]))
            pos_cost = pos.shares * pos.average_cost
            pos_value = pos.shares * current_price
            pnl_percent = ((pos_value - pos_cost) / pos_cost * 100) if pos_cost > 0 else Decimal("0")
            
            position_performances.append({
                "symbol": pos.stock_symbol,
                "pnl_percent": float(pnl_percent),
                "pnl": float(pos_value - pos_cost),
            })
            
            if pnl_percent > best_pnl_percent:
                best_pnl_percent = pnl_percent
                best_performer = pos.stock_symbol
            if pnl_percent < worst_pnl_percent:
                worst_pnl_percent = pnl_percent
                worst_performer = pos.stock_symbol
    
    # Get daily/weekly/monthly/quarterly P&L from snapshots
    today = datetime.utcnow().date()
    week_ago = today - timedelta(days=7)
    month_ago = today - timedelta(days=30)
    quarter_ago = today - timedelta(days=90)
    
    # Fetch snapshots for all periods
    result = await db.execute(
        select(PortfolioSnapshotModel)
        .where(
            and_(
                PortfolioSnapshotModel.user_id == user_id,
                func.date(PortfolioSnapshotModel.date) >= quarter_ago
            )
        )
        .order_by(PortfolioSnapshotModel.date.desc())
    )
    all_snapshots = result.scalars().all()
    
    daily_pnl = Decimal("0")
    weekly_pnl = Decimal("0")
    monthly_pnl = Decimal("0")
    quarterly_pnl = Decimal("0")
    yesterday_value = total_value
    week_ago_value = total_value
    month_ago_value = total_value
    quarter_ago_value = total_value
    
    if all_snapshots:
        # Get yesterday's snapshot (most recent before today)
        # Convert datetime to date for comparison
        yesterday_snapshot = next((s for s in all_snapshots if s.date.date() < today), None)
        if yesterday_snapshot:
            yesterday_value = yesterday_snapshot.total_value
            daily_pnl = total_value - yesterday_value
        
        # Get week ago snapshot
        week_snapshot = next((s for s in all_snapshots if s.date.date() <= week_ago), None)
        if week_snapshot:
            week_ago_value = week_snapshot.total_value
            weekly_pnl = total_value - week_ago_value
        
        # Get month ago snapshot
        month_snapshot = next((s for s in all_snapshots if s.date.date() <= month_ago), None)
        if month_snapshot:
            month_ago_value = month_snapshot.total_value
            monthly_pnl = total_value - month_ago_value
        
        # Get quarter ago snapshot
        quarter_snapshot = next((s for s in all_snapshots if s.date.date() <= quarter_ago), None)
        if quarter_snapshot:
            quarter_ago_value = quarter_snapshot.total_value
            quarterly_pnl = total_value - quarter_ago_value
    
    daily_pnl_percent = (daily_pnl / yesterday_value * 100) if yesterday_value > 0 else Decimal("0")
    weekly_pnl_percent = (weekly_pnl / week_ago_value * 100) if week_ago_value > 0 else Decimal("0")
    monthly_pnl_percent = (monthly_pnl / month_ago_value * 100) if month_ago_value > 0 else Decimal("0")
    quarterly_pnl_percent = (quarterly_pnl / quarter_ago_value * 100) if quarter_ago_value > 0 else Decimal("0")
    
    # Create snapshot for today if doesn't exist
    # Use date range for comparison (start of day to end of day)
    today_start = datetime.combine(today, datetime.min.time())
    today_end = datetime.combine(today, datetime.max.time())
    today_snapshot = await db.execute(
        select(PortfolioSnapshotModel).where(
            and_(
                PortfolioSnapshotModel.user_id == user_id,
                PortfolioSnapshotModel.date >= today_start,
                PortfolioSnapshotModel.date <= today_end
            )
        )
    )
    if not today_snapshot.scalar_one_or_none():
        snapshot = PortfolioSnapshotModel(
            user_id=user_id,
            date=datetime.utcnow(),
            total_value=total_value,
            cash_balance=wallet.balance,
            positions_value=positions_value,
        )
        db.add(snapshot)
        await db.commit()
    
    return PortfolioSummaryResponse(
        total_value=total_value,
        cash_balance=wallet.balance,
        positions_value=positions_value,
        total_pnl=total_pnl,
        total_pnl_percent=total_pnl_percent,
        daily_pnl=daily_pnl,
        daily_pnl_percent=daily_pnl_percent,
        weekly_pnl=weekly_pnl,
        weekly_pnl_percent=weekly_pnl_percent,
        monthly_pnl=monthly_pnl,
        monthly_pnl_percent=monthly_pnl_percent,
        quarterly_pnl=quarterly_pnl,
        quarterly_pnl_percent=quarterly_pnl_percent,
        positions_count=len(positions),
        winning_positions=winning,
        losing_positions=losing,
        best_performer=best_performer,
        worst_performer=worst_performer,
        best_performer_pnl_percent=best_pnl_percent if best_performer else None,
        worst_performer_pnl_percent=worst_pnl_percent if worst_performer else None
    )


# ---------------------------------------------------------------------------
# Portfolio Analytics — feeds the design-system Portfolio Analytics page
# ---------------------------------------------------------------------------
class AllocationSegment(BaseModel):
    label: str
    pct: float
    value: float
    color: str


class PortfolioAnalyticsResponse(BaseModel):
    total_value: float
    total_change_pct: float
    allocation: List[AllocationSegment]
    risk_score: float
    risk_label: str
    volatility_score: float
    sharpe_ratio: float
    max_drawdown_pct: float
    correlation_factor: float
    diversification_index: float
    positions_count: int


_SECTOR_COLORS = {
    "Technology": "primary",
    "Information Technology": "primary",
    "Communication Services": "secondary",
    "Healthcare": "ai-accent",
    "Health Care": "ai-accent",
    "Financials": "tertiary",
    "Financial Services": "tertiary",
    "Consumer Discretionary": "price-up",
    "Consumer Defensive": "price-flat",
    "Consumer Cyclical": "price-up",
    "Energy": "price-down",
    "Industrials": "secondary-container",
    "Materials": "tertiary-container",
    "Real Estate": "tertiary-fixed-dim",
    "Utilities": "mesh-lavender",
    "Other": "outline",
}


@router.get("/portfolio/analytics", response_model=PortfolioAnalyticsResponse)
async def get_portfolio_analytics(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Allocation + risk metrics for the new Portfolio Analytics page.

    Aggregates current positions by sector, then derives lightweight risk
    metrics (HHI-based concentration risk, position-count volatility proxy).
    """
    user_id = current_user["user_id"]

    pos_rows = await db.execute(
        select(PositionModel, StockModel)
        .join(StockModel, PositionModel.stock_id == StockModel.id, isouter=True)
        .where(PositionModel.user_id == user_id)
    )

    yahoo_client = get_stock_data_client()
    sector_buckets: dict[str, Decimal] = {}
    position_values: list[Decimal] = []
    total_unrealized_pct = Decimal("0")
    total_cost = Decimal("0")
    total_value_now = Decimal("0")

    for pos, stock in pos_rows.all():
        price_data = await yahoo_client.get_current_price(pos.stock_symbol)
        current_price = Decimal(str(price_data["price"])) if price_data else pos.average_cost
        current_value = pos.shares * current_price
        cost = pos.shares * pos.average_cost
        total_cost += cost
        total_value_now += current_value
        position_values.append(current_value)
        total_unrealized_pct += (current_value - cost)

        sector = (stock.sector if stock and stock.sector else "Other") or "Other"
        sector_buckets[sector] = sector_buckets.get(sector, Decimal("0")) + current_value

    allocations: List[AllocationSegment] = []
    if total_value_now > 0:
        for label, value in sorted(sector_buckets.items(), key=lambda kv: -kv[1]):
            pct = float((value / total_value_now) * 100)
            allocations.append(
                AllocationSegment(
                    label=label,
                    pct=round(pct, 2),
                    value=float(value),
                    color=_SECTOR_COLORS.get(label, "outline"),
                )
            )

    # Diversification: Herfindahl-Hirschman index normalized to 0-10 (higher = more diversified)
    weights = [
        float(v / total_value_now) for v in position_values if total_value_now > 0
    ]
    hhi = sum(w * w for w in weights) if weights else 1.0
    diversification_index = round(max(0.0, min(10.0, (1 - hhi) * 10)), 2)

    # Concentration risk = inverse of diversification, scaled to 0-100
    risk_score = round(100 - (diversification_index * 10), 1)
    if risk_score < 30:
        risk_label = "Conservative"
    elif risk_score < 60:
        risk_label = "Moderate"
    else:
        risk_label = "Aggressive"

    total_change_pct = float((total_unrealized_pct / total_cost) * 100) if total_cost > 0 else 0.0

    # Lightweight derived metrics (placeholders backed by simple heuristics)
    volatility_score = round(min(100.0, max(0.0, abs(total_change_pct) * 2 + risk_score * 0.3)), 1)
    sharpe_ratio = round((total_change_pct / max(volatility_score, 1.0)) * 5.0, 2)
    max_drawdown_pct = round(max(0.0, -min(0.0, total_change_pct)), 2)
    correlation_factor = round(min(1.0, max(0.0, 1.0 - diversification_index / 10.0)), 2)

    return PortfolioAnalyticsResponse(
        total_value=float(total_value_now),
        total_change_pct=round(total_change_pct, 2),
        allocation=allocations,
        risk_score=risk_score,
        risk_label=risk_label,
        volatility_score=volatility_score,
        sharpe_ratio=sharpe_ratio,
        max_drawdown_pct=max_drawdown_pct,
        correlation_factor=correlation_factor,
        diversification_index=diversification_index,
        positions_count=len(position_values),
    )

