"""
Wallet Entity - Virtual money management for paper trading
"""
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Optional
from enum import Enum


class TransactionType(Enum):
    """Types of wallet transactions"""

    DEPOSIT = "deposit"
    WITHDRAWAL = "withdrawal"
    BUY = "buy"
    SELL = "sell"
    DIVIDEND = "dividend"
    FEE = "fee"


class TransactionStatus(Enum):
    """Transaction status"""

    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class Wallet:
    """User's virtual wallet for paper trading"""

    id: Optional[int]
    user_id: int
    balance: Decimal = Decimal("0.00")
    total_deposited: Decimal = Decimal("0.00")
    total_withdrawn: Decimal = Decimal("0.00")
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def deposit(self, amount: Decimal) -> None:
        """Add funds to wallet"""
        if amount <= 0:
            raise ValueError("Deposit amount must be positive")
        self.balance += amount
        self.total_deposited += amount
        self.updated_at = datetime.utcnow()

    def withdraw(self, amount: Decimal) -> None:
        """Remove funds from wallet"""
        if amount <= 0:
            raise ValueError("Withdrawal amount must be positive")
        if amount > self.balance:
            raise ValueError("Insufficient balance")
        self.balance -= amount
        self.total_withdrawn += amount
        self.updated_at = datetime.utcnow()

    def can_afford(self, amount: Decimal) -> bool:
        """Check if wallet has sufficient balance"""
        return self.balance >= amount


@dataclass
class Transaction:
    """A single wallet transaction"""

    id: Optional[int]
    wallet_id: int
    user_id: int
    transaction_type: TransactionType
    amount: Decimal
    stock_id: Optional[int] = None
    stock_symbol: Optional[str] = None
    shares: Optional[Decimal] = None
    price_per_share: Optional[Decimal] = None
    status: TransactionStatus = TransactionStatus.COMPLETED
    description: Optional[str] = None
    reference_id: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)

    @property
    def is_trade(self) -> bool:
        """Check if transaction is a stock trade"""
        return self.transaction_type in [TransactionType.BUY, TransactionType.SELL]


@dataclass
class Position:
    """A stock position in user's portfolio"""

    id: Optional[int]
    user_id: int
    stock_id: int
    stock_symbol: str
    stock_name: str
    shares: Decimal
    average_cost: Decimal
    current_price: Optional[Decimal] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    @property
    def total_cost(self) -> Decimal:
        """Total cost basis"""
        return self.shares * self.average_cost

    @property
    def current_value(self) -> Optional[Decimal]:
        """Current market value"""
        if self.current_price:
            return self.shares * self.current_price
        return None

    @property
    def unrealized_pnl(self) -> Optional[Decimal]:
        """Unrealized profit/loss"""
        if self.current_value:
            return self.current_value - self.total_cost
        return None

    @property
    def unrealized_pnl_percent(self) -> Optional[Decimal]:
        """Unrealized profit/loss percentage"""
        if self.unrealized_pnl and self.total_cost > 0:
            return (self.unrealized_pnl / self.total_cost) * 100
        return None


@dataclass
class PortfolioSummary:
    """Summary of user's portfolio performance"""

    user_id: int
    total_value: Decimal
    total_cost: Decimal
    cash_balance: Decimal
    total_pnl: Decimal
    total_pnl_percent: Decimal
    daily_pnl: Decimal
    daily_pnl_percent: Decimal
    weekly_pnl: Decimal
    weekly_pnl_percent: Decimal
    monthly_pnl: Decimal
    monthly_pnl_percent: Decimal
    positions_count: int
    winning_positions: int
    losing_positions: int
    best_performer: Optional[str] = None
    worst_performer: Optional[str] = None
    updated_at: datetime = field(default_factory=datetime.utcnow)
