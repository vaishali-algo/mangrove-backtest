"""
Standardized error handling for MangroveApp.

This module provides:
- Standard error response format (flat structure)
- Error code constants
- Helper functions to format error responses with correlation IDs
- Custom exception classes for different error types
"""

from flask import g, has_request_context
from typing import Optional, Dict, Any


# Error Categories
VALIDATION_ERROR = "validation_error"
AUTHENTICATION_ERROR = "authentication_error"
AUTHORIZATION_ERROR = "authorization_error"
RATE_LIMIT_ERROR = "rate_limit_error"
INTERNAL_ERROR = "internal_error"
SERVICE_UNAVAILABLE = "service_unavailable"


# Error Codes
# Validation Errors (400)
INVALID_PROMPT_LENGTH = "INVALID_PROMPT_LENGTH"
MISSING_FIELD = "MISSING_FIELD"
INVALID_FORMAT = "INVALID_FORMAT"
INVALID_REQUEST = "INVALID_REQUEST"

# Authentication Errors (401)
MISSING_AUTH_TOKEN = "MISSING_AUTH_TOKEN"
INVALID_AUTH_TOKEN = "INVALID_AUTH_TOKEN"
TOKEN_DECODE_ERROR = "TOKEN_DECODE_ERROR"

# Authorization Errors (403)
INSUFFICIENT_PERMISSIONS = "INSUFFICIENT_PERMISSIONS"

# Rate Limit Errors (429)
RATE_LIMIT_EXCEEDED = "RATE_LIMIT_EXCEEDED"

# Internal Errors (500)
DATABASE_ERROR = "DATABASE_ERROR"
SERVICE_ERROR = "SERVICE_ERROR"
UNEXPECTED_ERROR = "UNEXPECTED_ERROR"

# Service Unavailable Errors (503)
AI_SERVICE_ERROR = "AI_SERVICE_ERROR"
EXTERNAL_SERVICE_ERROR = "EXTERNAL_SERVICE_ERROR"


def get_correlation_id() -> Optional[str]:
    """
    Get correlation ID from Flask context.
    
    Returns:
        Correlation ID string if available, None otherwise
    """
    if has_request_context() and hasattr(g, 'correlation_id'):
        return g.correlation_id
    return None


def format_error_response(
    error_category: str,
    message: str,
    code: str,
    http_status: int,
    retry_after: Optional[int] = None
) -> tuple[Dict[str, Any], int]:
    """
    Format a standardized error response.
    
    Args:
        error_category: Error category (validation_error, authentication_error, etc.)
        message: Human-readable error message
        code: Specific error code (INVALID_PROMPT_LENGTH, MISSING_FIELD, etc.)
        http_status: HTTP status code (400, 401, 403, 429, 500, 503)
        retry_after: Optional retry_after in seconds (for rate_limit_error and service_unavailable)
    
    Returns:
        Tuple of (error_response_dict, http_status_code)
    """
    response = {
        "error": error_category,
        "message": message,
        "code": code
    }
    
    # Add correlation ID if available
    correlation_id = get_correlation_id()
    if correlation_id:
        response["correlation_id"] = correlation_id
    
    # Add retry_after for rate limit and service unavailable errors
    if retry_after is not None:
        response["retry_after"] = retry_after
    
    return response, http_status


def get_error_from_exception(exception: Exception) -> tuple[str, str, str, int]:
    """
    Map common exceptions to error categories and codes.
    
    Args:
        exception: Exception instance
    
    Returns:
        Tuple of (error_category, message, code, http_status)
    """
    exception_type = type(exception).__name__
    exception_message = str(exception)
    
    # Map common exception types
    if isinstance(exception, ValueError):
        return (
            VALIDATION_ERROR,
            exception_message or "Invalid input provided",
            INVALID_FORMAT,
            400
        )
    elif isinstance(exception, KeyError):
        return (
            VALIDATION_ERROR,
            f"Missing required field: {exception_message}",
            MISSING_FIELD,
            400
        )
    else:
        # Default to internal error for unexpected exceptions
        return (
            INTERNAL_ERROR,
            exception_message or "An unexpected error occurred",
            UNEXPECTED_ERROR,
            500
        )


# Custom Exception Classes

class MangroveAppError(Exception):
    """Base exception class for MangroveApp errors."""
    
    def __init__(
        self,
        error_category: str,
        message: str,
        code: str,
        http_status: int,
        retry_after: Optional[int] = None
    ):
        self.error_category = error_category
        self.message = message
        self.code = code
        self.http_status = http_status
        self.retry_after = retry_after
        super().__init__(self.message)
    
    def to_response(self) -> tuple[Dict[str, Any], int]:
        """Convert exception to standardized error response."""
        return format_error_response(
            self.error_category,
            self.message,
            self.code,
            self.http_status,
            self.retry_after
        )


class ValidationError(MangroveAppError):
    """Validation error (400)."""
    
    def __init__(self, message: str, code: str = INVALID_FORMAT):
        super().__init__(
            VALIDATION_ERROR,
            message,
            code,
            400
        )


class AuthenticationError(MangroveAppError):
    """Authentication error (401)."""
    
    def __init__(self, message: str, code: str = MISSING_AUTH_TOKEN):
        super().__init__(
            AUTHENTICATION_ERROR,
            message,
            code,
            401
        )


class AuthorizationError(MangroveAppError):
    """Authorization error (403)."""
    
    def __init__(self, message: str, code: str = INSUFFICIENT_PERMISSIONS):
        super().__init__(
            AUTHORIZATION_ERROR,
            message,
            code,
            403
        )


class RateLimitError(MangroveAppError):
    """Rate limit error (429)."""
    
    def __init__(self, message: str, retry_after: int, code: str = RATE_LIMIT_EXCEEDED):
        super().__init__(
            RATE_LIMIT_ERROR,
            message,
            code,
            429,
            retry_after
        )


class InternalServerError(MangroveAppError):
    """Internal server error (500)."""
    
    def __init__(self, message: str, code: str = SERVICE_ERROR):
        super().__init__(
            INTERNAL_ERROR,
            message,
            code,
            500
        )


class ServiceUnavailableError(MangroveAppError):
    """Service unavailable error (503)."""
    
    def __init__(self, message: str, code: str = EXTERNAL_SERVICE_ERROR, retry_after: Optional[int] = None):
        super().__init__(
            SERVICE_UNAVAILABLE,
            message,
            code,
            503,
            retry_after
        )

