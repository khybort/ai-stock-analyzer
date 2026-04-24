"""Financials domain entities"""
from dataclasses import dataclass, field
from datetime import date
from typing import List, Optional


@dataclass
class FinancialStatement:
    year: int
    revenue: Optional[int] = None
    net_income: Optional[int] = None
    operating_cash_flow: Optional[int] = None
    free_cash_flow: Optional[int] = None
    total_assets: Optional[int] = None
    total_debt: Optional[int] = None
    cash_and_equivalents: Optional[int] = None

    def to_dict(self) -> dict:
        return {
            "year": self.year,
            "revenue": self.revenue,
            "net_income": self.net_income,
            "operating_cash_flow": self.operating_cash_flow,
            "free_cash_flow": self.free_cash_flow,
            "total_assets": self.total_assets,
            "total_debt": self.total_debt,
            "cash_and_equivalents": self.cash_and_equivalents,
        }


@dataclass
class Financials:
    symbol: str
    statements: List[FinancialStatement]
    updated_at: date = field(default_factory=date.today)

    def to_dict(self) -> dict:
        return {
            "symbol": self.symbol,
            "statements": [s.to_dict() for s in self.statements],
            "updated_at": self.updated_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Financials":
        statements = [
            FinancialStatement(**{k: v for k, v in s.items()})
            for s in data.get("statements", [])
        ]
        return cls(
            symbol=data["symbol"],
            statements=statements,
            updated_at=date.fromisoformat(data["updated_at"]) if "updated_at" in data else date.today(),
        )


@dataclass
class DCFResult:
    intrinsic_value: float
    current_price: float
    upside_pct: float
    wacc: float
    terminal_growth: float
    years_projected: int

    def to_dict(self) -> dict:
        return {
            "intrinsic_value": round(self.intrinsic_value, 2),
            "current_price": round(self.current_price, 2),
            "upside_pct": round(self.upside_pct, 2),
            "wacc": round(self.wacc, 4),
            "terminal_growth": round(self.terminal_growth, 4),
            "years_projected": self.years_projected,
        }
