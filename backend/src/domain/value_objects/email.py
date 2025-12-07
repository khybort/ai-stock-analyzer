"""Email value object"""
import re
from typing import Optional


class Email:
    """Email value object with validation"""
    
    EMAIL_PATTERN = re.compile(
        r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    )
    
    def __init__(self, value: str):
        if not self._is_valid(value):
            raise ValueError(f"Invalid email format: {value}")
        self._value = value.lower().strip()
    
    @classmethod
    def _is_valid(cls, email: str) -> bool:
        """Validate email format"""
        if not email or not isinstance(email, str):
            return False
        return bool(cls.EMAIL_PATTERN.match(email.strip()))
    
    @property
    def value(self) -> str:
        """Get email value"""
        return self._value
    
    def __eq__(self, other) -> bool:
        if not isinstance(other, Email):
            return False
        return self._value == other._value
    
    def __hash__(self) -> int:
        return hash(self._value)
    
    def __str__(self) -> str:
        return self._value
    
    def __repr__(self) -> str:
        return f"Email('{self._value}')"

