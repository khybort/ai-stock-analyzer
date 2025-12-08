"""Password value object"""
import re
import bcrypt

# Bcrypt rounds
BCRYPT_ROUNDS = 12


class Password:
    """Password value object with validation and hashing"""
    
    MIN_LENGTH = 8
    MAX_LENGTH = 128
    # Relaxed requirements for development - can be strengthened in production
    REQUIRE_UPPERCASE = False
    REQUIRE_LOWERCASE = False
    REQUIRE_DIGIT = False
    REQUIRE_SPECIAL = False
    
    def __init__(self, value: str, is_hashed: bool = False):
        if not is_hashed:
            if not self._is_valid(value):
                raise ValueError("Password does not meet requirements")
            self._plain_value = value
            self._hashed_value = self._hash_password(value)
        else:
            self._plain_value = None
            self._hashed_value = value
    
    @classmethod
    def _is_valid(cls, password: str) -> bool:
        """Validate password strength"""
        if not password or not isinstance(password, str):
            return False
        
        if len(password) < cls.MIN_LENGTH or len(password) > cls.MAX_LENGTH:
            return False
        
        if cls.REQUIRE_UPPERCASE and not re.search(r'[A-Z]', password):
            return False
        
        if cls.REQUIRE_LOWERCASE and not re.search(r'[a-z]', password):
            return False
        
        if cls.REQUIRE_DIGIT and not re.search(r'\d', password):
            return False
        
        if cls.REQUIRE_SPECIAL and not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            return False
        
        return True
    
    @classmethod
    def _hash_password(cls, password: str) -> str:
        """Hash password using bcrypt"""
        # Bcrypt has a 72 byte limit, truncate if necessary
        password_bytes = password.encode('utf-8')
        if len(password_bytes) > 72:
            password_bytes = password_bytes[:72]
        
        # Generate salt and hash
        salt = bcrypt.gensalt(rounds=BCRYPT_ROUNDS)
        hashed = bcrypt.hashpw(password_bytes, salt)
        return hashed.decode('utf-8')
    
    def verify(self, password: str) -> bool:
        """Verify password against hash"""
        password_bytes = password.encode('utf-8')
        if len(password_bytes) > 72:
            password_bytes = password_bytes[:72]
        hash_bytes = self._hashed_value.encode('utf-8')
        
        # Try direct bcrypt verification
        try:
            return bcrypt.checkpw(password_bytes, hash_bytes)
        except (ValueError, TypeError):
            # If direct bcrypt fails, try with passlib (for backward compatibility)
            try:
                from passlib.context import CryptContext
                pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
                return pwd_context.verify(password, self._hashed_value)
            except Exception:
                return False
    
    @property
    def hashed_value(self) -> str:
        """Get hashed password"""
        return self._hashed_value
    
    def __eq__(self, other) -> bool:
        if not isinstance(other, Password):
            return False
        return self._hashed_value == other._hashed_value
    
    def __hash__(self) -> int:
        return hash(self._hashed_value)
    
    def __repr__(self) -> str:
        return "Password(hashed=True)"

