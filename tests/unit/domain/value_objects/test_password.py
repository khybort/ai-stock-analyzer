"""Unit tests for Password value object"""
import pytest
from src.domain.value_objects.password import Password, InvalidPasswordError


class TestPassword:
    """Test Password value object"""
    
    def test_valid_password_creation(self):
        """Test creating password with valid format"""
        password = Password("ValidPassword123!")
        assert password.value == "ValidPassword123!"
    
    def test_password_hashing(self):
        """Test password is hashed correctly"""
        password = Password("TestPassword123!")
        hashed = password.hash()
        
        assert hashed != password.value
        assert len(hashed) > 0
        assert hashed.startswith("$2b$")  # bcrypt hash format
    
    def test_password_verification(self):
        """Test password verification"""
        password = Password("TestPassword123!")
        hashed = password.hash()
        
        # Verify correct password
        assert password.verify(hashed) is True
        
        # Verify incorrect password
        wrong_password = Password("WrongPassword123!")
        assert wrong_password.verify(hashed) is False
    
    def test_invalid_password_raises_error(self):
        """Test invalid password raises error"""
        # Too short
        with pytest.raises(InvalidPasswordError):
            Password("Short1!")
        
        # No uppercase
        with pytest.raises(InvalidPasswordError):
            Password("nouppercase123!")
        
        # No lowercase
        with pytest.raises(InvalidPasswordError):
            Password("NOLOWERCASE123!")
        
        # No digit
        with pytest.raises(InvalidPasswordError):
            Password("NoDigitPassword!")
        
        # No special character
        with pytest.raises(InvalidPasswordError):
            Password("NoSpecialChar123")
        
        # Empty password
        with pytest.raises(InvalidPasswordError):
            Password("")
    
    def test_password_equality(self):
        """Test password equality"""
        password1 = Password("TestPassword123!")
        password2 = Password("TestPassword123!")
        password3 = Password("OtherPassword123!")
        
        assert password1 == password2
        assert password1 != password3
    
    def test_password_hash_uniqueness(self):
        """Test that same password produces different hashes (due to salt)"""
        password = Password("TestPassword123!")
        hash1 = password.hash()
        hash2 = password.hash()
        
        # Hashes should be different due to salt
        assert hash1 != hash2
        
        # But both should verify correctly
        assert password.verify(hash1) is True
        assert password.verify(hash2) is True

