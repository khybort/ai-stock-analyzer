"""Wallet, transaction, position, and portfolio-snapshot models for paper trading."""
from sqlalchemy import Column, DateTime
from sqlalchemy import Enum as SQLEnum
from sqlalchemy import ForeignKey, Index, Integer, Numeric, String, UniqueConstraint
from sqlalchemy.sql import func

from src.domain.entities.wallet import TransactionStatus, TransactionType
from src.infrastructure.database.base import Base


class WalletModel(Base):
    """Per-user virtual cash wallet."""

    __tablename__ = "wallets"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, unique=True, index=True)
    balance = Column(Numeric(18, 2), nullable=False, default=0)
    total_deposited = Column(Numeric(18, 2), nullable=False, default=0)
    total_withdrawn = Column(Numeric(18, 2), nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    def __repr__(self):
        return f"<WalletModel(id={self.id}, user_id={self.user_id}, balance={self.balance})>"


class TransactionModel(Base):
    """Ledger of all wallet movements (deposits, withdrawals, trades, fees, dividends)."""

    __tablename__ = "wallet_transactions"

    id = Column(Integer, primary_key=True, index=True)
    wallet_id = Column(Integer, ForeignKey("wallets.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    transaction_type = Column(SQLEnum(TransactionType), nullable=False, index=True)
    amount = Column(Numeric(18, 2), nullable=False)
    stock_id = Column(Integer, ForeignKey("stocks.id"), nullable=True, index=True)
    stock_symbol = Column(String(20), nullable=True, index=True)
    shares = Column(Numeric(18, 4), nullable=True)
    price_per_share = Column(Numeric(18, 4), nullable=True)
    status = Column(SQLEnum(TransactionStatus), nullable=False, default=TransactionStatus.COMPLETED)
    description = Column(String(500), nullable=True)
    reference_id = Column(String(64), nullable=True, unique=True)
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )

    __table_args__ = (
        Index("idx_transaction_user_type", "user_id", "transaction_type"),
        Index("idx_transaction_user_created", "user_id", "created_at"),
    )

    def __repr__(self):
        return (
            f"<TransactionModel(id={self.id}, type={self.transaction_type}, amount={self.amount})>"
        )


class PositionModel(Base):
    """Open stock position (shares currently held by a user)."""

    __tablename__ = "positions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    stock_id = Column(Integer, ForeignKey("stocks.id"), nullable=False, index=True)
    stock_symbol = Column(String(20), nullable=False, index=True)
    stock_name = Column(String(255), nullable=False)
    shares = Column(Numeric(18, 4), nullable=False)
    average_cost = Column(Numeric(18, 4), nullable=False)
    current_price = Column(Numeric(18, 4), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    __table_args__ = (
        UniqueConstraint("user_id", "stock_id", name="uq_position_user_stock"),
        Index("idx_position_user_symbol", "user_id", "stock_symbol"),
    )

    def __repr__(self):
        return f"<PositionModel(id={self.id}, user_id={self.user_id}, symbol={self.stock_symbol}, shares={self.shares})>"


class PortfolioSnapshotModel(Base):
    """Daily snapshot of total portfolio value for historical tracking."""

    __tablename__ = "portfolio_snapshots"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    date = Column(DateTime(timezone=True), nullable=False, index=True)
    total_value = Column(Numeric(18, 2), nullable=False)
    cash_balance = Column(Numeric(18, 2), nullable=False)
    positions_value = Column(Numeric(18, 2), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    __table_args__ = (Index("idx_snapshot_user_date", "user_id", "date"),)

    def __repr__(self):
        return f"<PortfolioSnapshotModel(user_id={self.user_id}, date={self.date}, total={self.total_value})>"
