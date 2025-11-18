"""
Tests for standardized error handling implementation.

This module tests:
- Error response formatting
- Correlation ID inclusion
- Error code constants
- Custom exception classes
- Exception to error mapping
"""

import pytest
from flask import Flask, g
from unittest.mock import patch, MagicMock

from MangroveApp.utils.error_handler import (
    format_error_response,
    get_error_from_exception,
    get_correlation_id,
    MangroveAppError,
    ValidationError,
    AuthenticationError,
    AuthorizationError,
    RateLimitError,
    InternalServerError,
    ServiceUnavailableError,
    VALIDATION_ERROR,
    AUTHENTICATION_ERROR,
    AUTHORIZATION_ERROR,
    RATE_LIMIT_ERROR,
    INTERNAL_ERROR,
    SERVICE_UNAVAILABLE,
    MISSING_FIELD,
    INVALID_FORMAT,
    INVALID_REQUEST,
    MISSING_AUTH_TOKEN,
    INSUFFICIENT_PERMISSIONS,
    RATE_LIMIT_EXCEEDED,
    DATABASE_ERROR,
    SERVICE_ERROR,
    UNEXPECTED_ERROR,
    AI_SERVICE_ERROR,
)


@pytest.mark.fast
class TestErrorResponseFormatting:
    """Test error response formatting."""
    
    def test_format_error_response_basic(self):
        """Test basic error response formatting."""
        response, status = format_error_response(
            VALIDATION_ERROR,
            "Test error message",
            MISSING_FIELD,
            400
        )
        
        assert response["error"] == VALIDATION_ERROR
        assert response["message"] == "Test error message"
        assert response["code"] == MISSING_FIELD
        assert status == 400
        # Correlation ID not included when no Flask context
    
    def test_format_error_response_with_retry_after(self):
        """Test error response with retry_after field."""
        response, status = format_error_response(
            RATE_LIMIT_ERROR,
            "Rate limit exceeded",
            RATE_LIMIT_EXCEEDED,
            429,
            retry_after=45
        )
        
        assert response["error"] == RATE_LIMIT_ERROR
        assert response["message"] == "Rate limit exceeded"
        assert response["code"] == RATE_LIMIT_EXCEEDED
        assert response["retry_after"] == 45
        assert status == 429
    
    def test_format_error_response_with_correlation_id(self):
        """Test error response with correlation ID from Flask context."""
        app = Flask(__name__)
        with app.test_request_context():
            # Set correlation ID in Flask context
            g.correlation_id = "test-correlation-id-123"
            
            response, status = format_error_response(
                INTERNAL_ERROR,
                "Internal error",
                DATABASE_ERROR,
                500
            )
            
            assert response["correlation_id"] == "test-correlation-id-123"
            assert response["error"] == INTERNAL_ERROR
            assert response["message"] == "Internal error"
            assert response["code"] == DATABASE_ERROR


@pytest.mark.fast
class TestCorrelationID:
    """Test correlation ID retrieval."""
    
    def test_get_correlation_id_no_context(self):
        """Test getting correlation ID when no Flask context."""
        # Without Flask context, should return None
        result = get_correlation_id()
        assert result is None
    
    def test_get_correlation_id_with_context(self):
        """Test getting correlation ID from Flask context."""
        app = Flask(__name__)
        with app.test_request_context():
            g.correlation_id = "test-correlation-id-456"
            result = get_correlation_id()
            assert result == "test-correlation-id-456"


@pytest.mark.fast
class TestExceptionMapping:
    """Test exception to error code mapping."""
    
    def test_get_error_from_value_error(self):
        """Test mapping ValueError to validation error."""
        error = ValueError("Invalid input")
        category, message, code, status = get_error_from_exception(error)
        
        assert category == VALIDATION_ERROR
        assert "Invalid input" in message
        assert code == INVALID_FORMAT
        assert status == 400
    
    def test_get_error_from_key_error(self):
        """Test mapping KeyError to validation error."""
        error = KeyError("missing_field")
        category, message, code, status = get_error_from_exception(error)
        
        assert category == VALIDATION_ERROR
        assert "Missing required field" in message
        assert code == MISSING_FIELD
        assert status == 400
    
    def test_get_error_from_generic_exception(self):
        """Test mapping generic Exception to internal error."""
        error = Exception("Something went wrong")
        category, message, code, status = get_error_from_exception(error)
        
        assert category == INTERNAL_ERROR
        assert "Something went wrong" in message
        assert code == UNEXPECTED_ERROR
        assert status == 500


@pytest.mark.fast
class TestCustomExceptions:
    """Test custom exception classes."""
    
    def test_validation_error(self):
        """Test ValidationError exception."""
        error = ValidationError("Invalid input", MISSING_FIELD)
        
        assert error.error_category == VALIDATION_ERROR
        assert error.message == "Invalid input"
        assert error.code == MISSING_FIELD
        assert error.http_status == 400
        assert error.retry_after is None
        
        # Test to_response method
        response, status = error.to_response()
        assert response["error"] == VALIDATION_ERROR
        assert response["message"] == "Invalid input"
        assert response["code"] == MISSING_FIELD
        assert status == 400
    
    def test_authentication_error(self):
        """Test AuthenticationError exception."""
        error = AuthenticationError("No token provided", MISSING_AUTH_TOKEN)
        
        assert error.error_category == AUTHENTICATION_ERROR
        assert error.message == "No token provided"
        assert error.code == MISSING_AUTH_TOKEN
        assert error.http_status == 401
    
    def test_authorization_error(self):
        """Test AuthorizationError exception."""
        error = AuthorizationError("Insufficient permissions", INSUFFICIENT_PERMISSIONS)
        
        assert error.error_category == AUTHORIZATION_ERROR
        assert error.message == "Insufficient permissions"
        assert error.code == INSUFFICIENT_PERMISSIONS
        assert error.http_status == 403
    
    def test_rate_limit_error(self):
        """Test RateLimitError exception."""
        error = RateLimitError("Rate limit exceeded", 45, RATE_LIMIT_EXCEEDED)
        
        assert error.error_category == RATE_LIMIT_ERROR
        assert error.message == "Rate limit exceeded"
        assert error.code == RATE_LIMIT_EXCEEDED
        assert error.http_status == 429
        assert error.retry_after == 45
        
        # Test to_response includes retry_after
        response, status = error.to_response()
        assert response["retry_after"] == 45
    
    def test_internal_server_error(self):
        """Test InternalServerError exception."""
        error = InternalServerError("Database error", DATABASE_ERROR)
        
        assert error.error_category == INTERNAL_ERROR
        assert error.message == "Database error"
        assert error.code == DATABASE_ERROR
        assert error.http_status == 500
    
    def test_service_unavailable_error(self):
        """Test ServiceUnavailableError exception."""
        error = ServiceUnavailableError(
            "AI service unavailable",
            AI_SERVICE_ERROR,
            retry_after=60
        )
        
        assert error.error_category == SERVICE_UNAVAILABLE
        assert error.message == "AI service unavailable"
        assert error.code == AI_SERVICE_ERROR
        assert error.http_status == 503
        assert error.retry_after == 60
        
        # Test to_response includes retry_after
        response, status = error.to_response()
        assert response["retry_after"] == 60


@pytest.mark.fast
class TestErrorCodes:
    """Test error code constants."""
    
    def test_error_categories(self):
        """Test error category constants."""
        assert VALIDATION_ERROR == "validation_error"
        assert AUTHENTICATION_ERROR == "authentication_error"
        assert AUTHORIZATION_ERROR == "authorization_error"
        assert RATE_LIMIT_ERROR == "rate_limit_error"
        assert INTERNAL_ERROR == "internal_error"
        assert SERVICE_UNAVAILABLE == "service_unavailable"
    
    def test_validation_error_codes(self):
        """Test validation error codes."""
        assert MISSING_FIELD == "MISSING_FIELD"
        assert INVALID_FORMAT == "INVALID_FORMAT"
        assert INVALID_REQUEST == "INVALID_REQUEST"
    
    def test_authentication_error_codes(self):
        """Test authentication error codes."""
        assert MISSING_AUTH_TOKEN == "MISSING_AUTH_TOKEN"
    
    def test_internal_error_codes(self):
        """Test internal error codes."""
        assert DATABASE_ERROR == "DATABASE_ERROR"
        assert SERVICE_ERROR == "SERVICE_ERROR"
        assert UNEXPECTED_ERROR == "UNEXPECTED_ERROR"


# Fixtures

@pytest.fixture
def app_context():
    """Create Flask application and request context for testing."""
    app = Flask(__name__)
    app_ctx = app.app_context()
    app_ctx.push()
    
    # Also push request context since has_request_context() checks for request context
    with app.test_request_context():
        yield app
    
    app_ctx.pop()

