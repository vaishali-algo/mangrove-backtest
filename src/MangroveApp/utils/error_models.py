"""
Flask-RESTX error models for Swagger documentation.

This module provides standard error models that can be used across all
Flask-RESTX namespaces for consistent Swagger documentation.
"""

from flask_restx import fields


def create_error_model(api):
    """
    Create standard error model for Swagger documentation.
    
    Args:
        api: Flask-RESTX Api instance
    
    Returns:
        Flask-RESTX model for error responses
    """
    return api.model('Error', {
        'error': fields.String(
            required=True,
            description='Error category (validation_error, authentication_error, authorization_error, rate_limit_error, internal_error, service_unavailable)'
        ),
        'message': fields.String(
            required=True,
            description='Human-readable error message'
        ),
        'code': fields.String(
            required=True,
            description='Specific error code (e.g., INVALID_PROMPT_LENGTH, MISSING_AUTH_TOKEN)'
        ),
        'correlation_id': fields.String(
            description='Request correlation ID for tracing'
        ),
        'retry_after': fields.Integer(
            description='Retry after this many seconds (for rate_limit_error and service_unavailable errors)'
        )
    })

