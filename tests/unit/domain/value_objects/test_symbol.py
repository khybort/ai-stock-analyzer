"""Unit tests for Symbol value object"""
import pytest
from src.domain.value_objects.symbol import Symbol, InvalidSymbolError


class TestSymbol:
    """Test Symbol value object"""
    
    def test_valid_symbol_creation(self):
        """Test creating symbol with valid format"""
        symbol = Symbol("AAPL")
        assert symbol.value == "AAPL"
    
    def test_symbol_uppercase_conversion(self):
        """Test symbol is converted to uppercase"""
        symbol = Symbol("aapl")
        assert symbol.value == "AAPL"
        
        symbol = Symbol("msft")
        assert symbol.value == "MSFT"
    
    def test_invalid_symbol_raises_error(self):
        """Test invalid symbol raises error"""
        # Too short
        with pytest.raises(InvalidSymbolError):
            Symbol("AA")
        
        # Too long
        with pytest.raises(InvalidSymbolError):
            Symbol("TOOLONGSYMBOL")
        
        # Contains invalid characters
        with pytest.raises(InvalidSymbolError):
            Symbol("AAP-L")
        
        with pytest.raises(InvalidSymbolError):
            Symbol("AAP L")
        
        with pytest.raises(InvalidSymbolError):
            Symbol("AAP.L")
        
        # Empty symbol
        with pytest.raises(InvalidSymbolError):
            Symbol("")
    
    def test_symbol_equality(self):
        """Test symbol equality"""
        symbol1 = Symbol("AAPL")
        symbol2 = Symbol("AAPL")
        symbol3 = Symbol("MSFT")
        
        assert symbol1 == symbol2
        assert symbol1 != symbol3
    
    def test_symbol_hash(self):
        """Test symbol can be used in sets/dicts"""
        symbol1 = Symbol("AAPL")
        symbol2 = Symbol("AAPL")
        symbol3 = Symbol("MSFT")
        
        symbol_set = {symbol1, symbol2, symbol3}
        assert len(symbol_set) == 2  # symbol1 and symbol2 are equal
    
    def test_valid_symbols(self):
        """Test various valid symbol formats"""
        valid_symbols = ["AAPL", "MSFT", "GOOGL", "TSLA", "AMZN", "NVDA"]
        
        for sym in valid_symbols:
            symbol = Symbol(sym)
            assert symbol.value == sym.upper()

