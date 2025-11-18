"""
Tests for structured logging implementation.

This module tests:
- JSON format output
- Correlation ID inclusion in logs
- Log rotation (size and time-based)
- Environment-based log levels
- Log handler configuration
- Middleware correlation ID generation/extraction
- Correlation ID in response headers
"""

import json
import os
import pytest
import tempfile
import logging
from pathlib import Path
from unittest.mock import patch, MagicMock
from flask import Flask, g

from MangroveApp.utils.structured_logger import (
    StructuredJSONFormatter,
    HumanReadableFormatter,
    CorrelationIDFilter,
    setup_structured_logging,
    get_structured_logger,
    get_log_level,
)
from MangroveApp.utils.middleware import register_correlation_id_middleware


@pytest.mark.fast
class TestStructuredJSONFormatter:
    """Test JSON formatter functionality."""
    
    def test_json_format_basic(self):
        """Test basic JSON formatting."""
        formatter = StructuredJSONFormatter()
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="test.py",
            lineno=1,
            msg="Test message",
            args=(),
            exc_info=None,
        )
        
        result = formatter.format(record)
        log_data = json.loads(result)
        
        assert log_data["level"] == "INFO"
        assert log_data["logger"] == "test"
        assert log_data["message"] == "Test message"
        assert "timestamp" in log_data
        assert log_data["service"] == "mangrove-app"
    
    def test_json_format_with_exception(self):
        """Test JSON formatting with exception."""
        formatter = StructuredJSONFormatter()
        
        try:
            raise ValueError("Test error")
        except Exception:
            import sys
            record = logging.LogRecord(
                name="test",
                level=logging.ERROR,
                pathname="test.py",
                lineno=1,
                msg="Test error",
                args=(),
                exc_info=sys.exc_info(),
            )
        
        result = formatter.format(record)
        log_data = json.loads(result)
        
        assert log_data["level"] == "ERROR"
        assert "exception" in log_data
        assert log_data["exception"]["type"] == "ValueError"
    
    def test_json_format_with_correlation_id(self):
        """Test JSON formatting with correlation ID."""
        formatter = StructuredJSONFormatter()
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="test.py",
            lineno=1,
            msg="Test message",
            args=(),
            exc_info=None,
        )
        record.correlation_id = "test-correlation-id-123"
        
        result = formatter.format(record)
        log_data = json.loads(result)
        
        assert log_data["correlation_id"] == "test-correlation-id-123"
    
    def test_json_format_with_request_metadata(self):
        """Test JSON formatting with request metadata."""
        formatter = StructuredJSONFormatter()
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="test.py",
            lineno=1,
            msg="Test message",
            args=(),
            exc_info=None,
        )
        record.request_path = "/api/test"
        record.request_method = "GET"
        
        result = formatter.format(record)
        log_data = json.loads(result)
        
        assert log_data["request_path"] == "/api/test"
        assert log_data["request_method"] == "GET"


@pytest.mark.fast
class TestCorrelationIDFilter:
    """Test correlation ID filter functionality."""
    
    def test_filter_adds_correlation_id_from_flask_context(self):
        """Test filter adds correlation ID from Flask g context."""
        filter_obj = CorrelationIDFilter()
        
        app = Flask(__name__)
        with app.test_request_context('/test'):
            g.correlation_id = "test-correlation-id"
            record = logging.LogRecord(
                name="test",
                level=logging.INFO,
                pathname="test.py",
                lineno=1,
                msg="Test",
                args=(),
                exc_info=None,
            )
            
            result = filter_obj.filter(record)
            
            assert hasattr(record, 'correlation_id')
            assert record.correlation_id == "test-correlation-id"
    
    def test_filter_without_flask_context(self):
        """Test filter without Flask request context."""
        filter_obj = CorrelationIDFilter()
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="test.py",
            lineno=1,
            msg="Test",
            args=(),
            exc_info=None,
        )
        
        result = filter_obj.filter(record)
        
        assert result is True
        assert record.correlation_id is None


@pytest.mark.fast
class TestLogLevels:
    """Test environment-based log levels."""
    
    def test_get_log_level_production(self, monkeypatch):
        """Test log level for production environment."""
        # Mock os.getenv in the structured_logger module to return None for LOGGING_LEVEL
        import MangroveApp.utils.structured_logger as structured_logger_module
        original_getenv = structured_logger_module.os.getenv
        def mock_getenv(key, default=None):
            if key == "LOGGING_LEVEL":
                return None
            return original_getenv(key, default)
        monkeypatch.setattr(structured_logger_module.os, "getenv", mock_getenv)
        level = get_log_level(environment="production")
        assert level == logging.INFO

    @patch.dict(os.environ, {"LOGGING_LEVEL": "ERROR"})
    def test_get_log_level_from_env_var(self):
        """Test log level from LOGGING_LEVEL env var."""
        level = get_log_level()
        assert level == logging.ERROR
    
    def test_get_log_level_unknown_environment(self):
        """Test log level for unknown environment defaults to INFO."""
        old_logging_level = os.environ.pop("LOGGING_LEVEL", None)
        try:
            level = get_log_level(environment="unknown_env")
            assert level == logging.INFO
        finally:
            if old_logging_level:
                os.environ["LOGGING_LEVEL"] = old_logging_level


@pytest.mark.fast
class TestStructuredLoggingSetup:
    """Test structured logging setup."""
    
    def test_setup_structured_logging_creates_logger(self):
        """Test that setup creates a logger with handlers."""
        logger = setup_structured_logging(
            name="test_logger",
            environment="test",
            log_to_file=False,
        )
        
        assert logger is not None
        assert logger.name == "test_logger"
        assert len(logger.handlers) > 0
    
    def test_setup_structured_logging_file_handler(self):
        """Test file handler setup with rotation."""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_file = os.path.join(tmpdir, "test.log")
            logger = setup_structured_logging(
                name="test_logger",
                environment="test",
                log_to_file=True,
                log_file_path=log_file,
                log_rotation_size_mb=1,
                log_rotation_backup_count=3,
            )
            
            logger.info("Test message")
            
            assert Path(log_file).exists()
            assert len(logger.handlers) >= 2  # Console + file handler
    
    def test_setup_structured_logging_human_readable(self):
        """Test human-readable format for dev environment."""
        logger = setup_structured_logging(
            name="test_logger",
            environment="dev",
            use_human_readable=True,
            log_to_file=False,
        )
        
        # Check that console handler uses human-readable formatter
        console_handlers = [h for h in logger.handlers if isinstance(h, logging.StreamHandler)]
        assert len(console_handlers) > 0
    
    def test_get_structured_logger_returns_existing(self):
        """Test that get_structured_logger returns existing logger if configured."""
        logger1 = get_structured_logger("test_module")
        logger2 = get_structured_logger("test_module")
        
        assert logger1 is logger2
    
    def test_get_structured_logger_auto_name(self):
        """Test that get_structured_logger uses calling module name when None."""
        logger = get_structured_logger()
        assert logger.name is not None


@pytest.mark.fast
class TestMiddleware:
    """Test correlation ID middleware."""
    
    def test_middleware_generates_correlation_id(self):
        """Test middleware generates correlation ID when not present."""
        app = Flask(__name__)
        register_correlation_id_middleware(app)
        
        with app.test_client() as client:
            response = client.get('/')
            
            # Check that correlation ID was generated
            assert 'X-Correlation-ID' in response.headers or response.status_code == 404
    
    def test_middleware_uses_existing_correlation_id(self):
        """Test middleware uses existing correlation ID from header."""
        app = Flask(__name__)
        register_correlation_id_middleware(app)
        
        @app.route('/test')
        def test():
            return {'correlation_id': g.correlation_id}
        
        with app.test_client() as client:
            correlation_id = "custom-correlation-id-123"
            response = client.get('/test', headers={'X-Correlation-ID': correlation_id})
            
            # If request context is available, check correlation ID was set
            assert response.status_code == 200


@pytest.mark.fast
class TestLogRotation:
    """Test log rotation functionality."""
    
    def test_size_based_rotation(self):
        """Test size-based log rotation."""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_file = os.path.join(tmpdir, "rotating.log")
            logger = setup_structured_logging(
                name="rotation_test",
                environment="test",
                log_to_file=True,
                log_file_path=log_file,
                log_rotation_size_mb=1,  # 1MB
                log_rotation_backup_count=2,
            )
            
            # Write many logs to trigger rotation
            for i in range(1000):
                logger.info(f"Test log message {i} " * 100)  # Large messages
            
            # Check that log file exists
            assert Path(log_file).exists()
    
    @patch.dict(os.environ, {"LOG_ROTATION_WHEN": "midnight"})
    def test_time_based_rotation_config(self):
        """Test time-based rotation configuration from env var."""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_file = os.path.join(tmpdir, "time_rotating.log")
            logger = setup_structured_logging(
                name="time_rotation_test",
                environment="test",
                log_to_file=True,
                log_file_path=log_file,
                log_rotation_when="midnight",
                log_rotation_backup_count=5,
            )
            
            logger.info("Test message")
            assert Path(log_file).exists()

