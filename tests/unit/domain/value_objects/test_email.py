"""Unit tests for Email value object"""
import pytest
from src.domain.value_objects.email import Email, InvalidEmailError


class TestEmail:
    """Test Email value object"""
    
    def test_valid_email_creation(self):
        """Test creating email with valid format"""
        email = Email("test@example.com")
        assert email.value == "test@example.com"
    
    def test_email_lowercase_conversion(self):
        """Test email is converted to lowercase"""
        email = Email("Test@Example.COM")
        assert email.value == "test@example.com"
    
    def test_invalid_email_raises_error(self):
        """Test invalid email raises error"""
        with pytest.raises(InvalidEmailError):
            Email("invalid-email")
        
        with pytest.raises(InvalidEmailError):
            Email("test@")
        
        with pytest.raises(InvalidEmailError):
            Email("@example.com")
        
        with pytest.raises(InvalidEmailError):
            Email("")
    
    def test_email_equality(self):
        """Test email equality"""
        email1 = Email("test@example.com")
        email2 = Email("test@example.com")
        email3 = Email("other@example.com")
        
        assert email1 == email2
        assert email1 != email3
    
    def test_email_hash(self):
        """Test email can be used in sets/dicts"""
        email1 = Email("test@example.com")
        email2 = Email("test@example.com")
        email3 = Email("other@example.com")
        
        email_set = {email1, email2, email3}
        assert len(email_set) == 2  # email1 and email2 are equal

