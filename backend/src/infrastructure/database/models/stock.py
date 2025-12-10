"""Stock database models"""
from sqlalchemy import Column, Integer, String, DateTime, Numeric, ForeignKey, Index
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from src.infrastructure.database.base import Base


class StockModel(Base):
    """Stock database model"""
    __tablename__ = "stocks"
    
    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(10), unique=True, index=True, nullable=False)
    name = Column(String(255), nullable=False)
    exchange = Column(String(50), nullable=False, index=True)
    sector = Column(String(100), nullable=True)
    industry = Column(String(100), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Relationships
    prices = relationship("StockPriceModel", back_populates="stock", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index("idx_stock_symbol_exchange", "symbol", "exchange"),
        Index("idx_stock_sector", "sector"),  # For sector-based filtering
        Index("idx_stock_industry", "industry"),  # For industry-based filtering
        Index("idx_stock_sector_industry", "sector", "industry"),  # Composite index for sector+industry queries
    )
    
    def __repr__(self):
        return f"<StockModel(id={self.id}, symbol={self.symbol}, name={self.name})>"


class StockPriceModel(Base):
    """Stock price database model"""
    __tablename__ = "stock_prices"
    
    id = Column(Integer, primary_key=True, index=True)
    stock_id = Column(Integer, ForeignKey("stocks.id"), nullable=False, index=True)
    price = Column(Numeric(10, 2), nullable=False)
    volume = Column(Integer, nullable=False)
    timestamp = Column(DateTime(timezone=True), nullable=False, index=True)
    open_price = Column(Numeric(10, 2), nullable=True)
    high_price = Column(Numeric(10, 2), nullable=True)
    low_price = Column(Numeric(10, 2), nullable=True)
    close_price = Column(Numeric(10, 2), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Relationships
    stock = relationship("StockModel", back_populates="prices")
    
    __table_args__ = (
        Index("idx_stock_price_timestamp", "stock_id", "timestamp"),
        Index("idx_stock_price_created", "stock_id", "created_at"),
    )
    
    def __repr__(self):
        return f"<StockPriceModel(id={self.id}, stock_id={self.stock_id}, price={self.price})>"

