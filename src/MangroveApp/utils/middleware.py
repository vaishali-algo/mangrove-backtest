"""
Flask middleware for correlation ID tracking.

This module provides middleware to:
- Generate or extract correlation IDs from requests
- Store correlation IDs in Flask context
- Add correlation IDs to response headers
"""

import uuid
from flask import g, request, has_request_context


def register_correlation_id_middleware(app):
    """
    Register correlation ID middleware with Flask app.
    
    The middleware:
    - Extracts correlation ID from X-Correlation-ID header, or generates one if not present
    - Stores correlation ID in Flask g context for use in logging
    - Adds correlation ID to response headers as X-Correlation-ID
    
    Args:
        app: Flask application instance
    """
    
    @app.before_request
    def add_correlation_id():
        """Extract or generate correlation ID and store in Flask context."""
        # Check if correlation ID is already in request headers
        correlation_id = request.headers.get('X-Correlation-ID')
        
        # If not present, generate a new one
        if not correlation_id:
            correlation_id = str(uuid.uuid4())
        
        # Store in Flask g context for use throughout request lifecycle
        g.correlation_id = correlation_id
    
    @app.after_request
    def add_correlation_id_header(response):
        """Add correlation ID to response headers."""
        if has_request_context() and hasattr(g, 'correlation_id'):
            response.headers['X-Correlation-ID'] = g.correlation_id
        return response

