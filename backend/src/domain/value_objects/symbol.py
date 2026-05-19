"""Stock symbol value object"""
import re
from typing import Optional


class Symbol:
    """Stock symbol value object with validation.

    Pattern accepts:
      AAPL                US equity
      BRK.B / BRK-B       US class shares (dot or dash separator)
      TL0.DE / 1TSLA.MI   international suffixes (digits allowed)
      9988.HK             numeric Hong Kong/etc tickers
    """

    SYMBOL_PATTERN = re.compile(r'^[A-Z0-9]{1,6}([.\-][A-Z0-9]{1,4})?$')
    MAX_LENGTH = 12
    
    def __init__(self, value: str):
        if not self._is_valid(value):
            raise ValueError(f"Invalid stock symbol format: {value}")
        self._value = value.upper().strip()
    
    @classmethod
    def _is_valid(cls, symbol: str) -> bool:
        """Validate symbol format"""
        if not symbol or not isinstance(symbol, str):
            return False
        
        symbol = symbol.strip().upper()
        
        if len(symbol) > cls.MAX_LENGTH:
            return False
        
        # Basic format check (e.g., AAPL, BRK.B, TSLA)
        return bool(cls.SYMBOL_PATTERN.match(symbol))
    
    @property
    def value(self) -> str:
        """Get symbol value"""
        return self._value
    
    def __eq__(self, other) -> bool:
        if not isinstance(other, Symbol):
            return False
        return self._value == other._value
    
    def __hash__(self) -> int:
        return hash(self._value)
    
    def __str__(self) -> str:
        return self._value
    
    def __repr__(self) -> str:
        return f"Symbol('{self._value}')"

