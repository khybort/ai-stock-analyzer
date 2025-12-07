"""Price value object"""
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional


class Price:
    """Price value object with validation"""
    
    MIN_VALUE = Decimal("0.00")
    MAX_VALUE = Decimal("999999.99")
    PRECISION = 2
    
    def __init__(self, value: Decimal | float | str):
        decimal_value = Decimal(str(value))
        
        if decimal_value < self.MIN_VALUE:
            raise ValueError(f"Price cannot be negative: {value}")
        
        if decimal_value > self.MAX_VALUE:
            raise ValueError(f"Price exceeds maximum: {value}")
        
        # Round to 2 decimal places
        self._value = decimal_value.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        )
    
    @property
    def value(self) -> Decimal:
        """Get price value"""
        return self._value
    
    def __add__(self, other) -> "Price":
        """Add two prices"""
        if isinstance(other, Price):
            return Price(self._value + other._value)
        return Price(self._value + Decimal(str(other)))
    
    def __sub__(self, other) -> "Price":
        """Subtract two prices"""
        if isinstance(other, Price):
            return Price(self._value - other._value)
        return Price(self._value - Decimal(str(other)))
    
    def __mul__(self, other) -> "Price":
        """Multiply price"""
        return Price(self._value * Decimal(str(other)))
    
    def __truediv__(self, other) -> "Price":
        """Divide price"""
        divisor = Decimal(str(other))
        if divisor == 0:
            raise ValueError("Cannot divide by zero")
        return Price(self._value / divisor)
    
    def __lt__(self, other) -> bool:
        if isinstance(other, Price):
            return self._value < other._value
        return self._value < Decimal(str(other))
    
    def __le__(self, other) -> bool:
        if isinstance(other, Price):
            return self._value <= other._value
        return self._value <= Decimal(str(other))
    
    def __gt__(self, other) -> bool:
        if isinstance(other, Price):
            return self._value > other._value
        return self._value > Decimal(str(other))
    
    def __ge__(self, other) -> bool:
        if isinstance(other, Price):
            return self._value >= other._value
        return self._value >= Decimal(str(other))
    
    def __eq__(self, other) -> bool:
        if isinstance(other, Price):
            return self._value == other._value
        return self._value == Decimal(str(other))
    
    def __hash__(self) -> int:
        return hash(self._value)
    
    def __str__(self) -> str:
        return f"${self._value:.2f}"
    
    def __repr__(self) -> str:
        return f"Price({self._value})"
    
    def calculate_change_percent(self, previous_price: "Price") -> Decimal:
        """Calculate percentage change from previous price"""
        if previous_price._value == 0:
            return Decimal("0.00")
        change = ((self._value - previous_price._value) / previous_price._value) * 100
        return change.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

