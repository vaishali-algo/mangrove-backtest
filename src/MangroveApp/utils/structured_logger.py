"""
Unified structured logging for MangroveApp.

This module provides standardized structured logging across all domains with:
- JSON format output (ELK stack compatible)
- Correlation ID support (from Flask context, when available)
- Log rotation (size-based)
- Environment-based configuration
- Support for console and file handlers
- Clean, non-invasive logging (no third-party library pollution)
"""

import json
import logging
import logging.handlers
import os
import sys
import traceback
from pathlib import Path
from typing import Optional
from datetime import datetime

# Flask imports - optional, only used if Flask is available
try:
    from flask import g, has_request_context, request
    HAS_FLASK = True
except ImportError:
    HAS_FLASK = False


# Global shared log file path - created once per base path
_shared_log_file_path: Optional[Path] = None
_log_file_base_path: Optional[str] = None  # Track which base path is being used


def _get_shared_log_file_path(base_path: Optional[str] = None) -> Path:
    """
    Get the shared log file path for this application run.
    
    All loggers using the SAME base path share the SAME timestamped file.
    If called with a DIFFERENT base path, creates a new timestamped file.
    This supports multi-backend storage (local paths, S3 buckets, GCS, etc.)
    and per-workflow path overrides.
    
    Args:
        base_path: Override base directory (defaults to LOG_FILE_PATH env var or 'logs')
                   Can be local path, S3 bucket, GCS bucket, etc.
    
    Returns:
        Full path to log file with timestamp appended
    """
    global _shared_log_file_path, _log_file_base_path
    
    # Get base path (priority: parameter > env var > default)
    effective_base = base_path or os.getenv("LOG_FILE_PATH", "logs")
    
    # If base path changed, reset shared path (new workflow/backend or different storage)
    if _log_file_base_path != effective_base:
        _shared_log_file_path = None
        _log_file_base_path = effective_base
    
    # Create timestamped file if not already created for this base path
    if _shared_log_file_path is None:
        log_dir = Path(effective_base)
        log_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y-%m-%d-%H-%M-%S")
        _shared_log_file_path = log_dir / f"app-{timestamp}.log"
    
    return _shared_log_file_path


class CorrelationIDFilter(logging.Filter):
    """Filter that adds correlation ID to log records from Flask context (if available)."""
    
    def filter(self, record):
        if HAS_FLASK and has_request_context():
            record.correlation_id = getattr(g, 'correlation_id', None)
            record.request_path = getattr(request, 'path', None)
            record.request_method = getattr(request, 'method', None)
        else:
            record.correlation_id = None
            record.request_path = None
            record.request_method = None
        return True


class StructuredJSONFormatter(logging.Formatter):
    """
    JSON formatter for structured logging compatible with ELK stack.
    
    Includes:
    - Timestamp (ISO 8601 format)
    - Log level
    - Logger name
    - Message
    - Correlation ID (from Flask context, if available)
    - Request metadata (path, method)
    - Service name and environment
    - Exception information (if present)
    - Additional context fields
    """
    
    def __init__(self, service_name: str = "mangrove-app", environment: Optional[str] = None):
        super().__init__()
        self.service_name = service_name
        self.environment = environment or os.getenv("ENVIRONMENT", os.getenv("FLASK_ENV", "production"))
    
    def format(self, record):
        """Format log record as JSON."""
        log_data = {
            "timestamp": datetime.fromtimestamp(record.created).isoformat() + "Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "service": self.service_name,
            "environment": self.environment,
        }
        
        # Add correlation ID if available
        if hasattr(record, 'correlation_id') and record.correlation_id:
            log_data["correlation_id"] = record.correlation_id
        
        # Add request metadata if available
        if hasattr(record, 'request_path') and record.request_path:
            log_data["request_path"] = record.request_path
            log_data["request_method"] = getattr(record, 'request_method', None)
        
        # Add exception information if present
        if record.exc_info:
            log_data["exception"] = {
                "type": record.exc_info[0].__name__ if record.exc_info[0] else None,
                "message": str(record.exc_info[1]) if record.exc_info[1] else None,
                "traceback": traceback.format_exception(*record.exc_info),
            }
        
        # Add standard extra fields if present
        if hasattr(record, 'user_id'):
            log_data["user_id"] = record.user_id
        if hasattr(record, 'org_id'):
            log_data["org_id"] = record.org_id
        if hasattr(record, 'session_id'):
            log_data["session_id"] = record.session_id
        
        # Add any extra fields passed via extra parameter
        excluded_fields = {
            'name', 'msg', 'args', 'created', 'filename', 
            'funcName', 'levelname', 'levelno', 'lineno', 
            'module', 'msecs', 'message', 'pathname', 'process', 
            'processName', 'relativeCreated', 'thread', 'threadName',
            'exc_info', 'exc_text', 'stack_info', 'correlation_id',
            'request_path', 'request_method', 'user_id', 'org_id', 'session_id'
        }
        extra_fields = {k: v for k, v in record.__dict__.items() 
                       if k not in excluded_fields and not k.startswith('_')}
        if extra_fields:
            log_data["extra"] = extra_fields
        
        return json.dumps(log_data)


class HumanReadableFormatter(logging.Formatter):
    """
    Human-readable formatter for development environments.
    
    Uses a more readable format for console output during development.
    """
    
    def format(self, record):
        correlation_id = ""
        if hasattr(record, 'correlation_id') and record.correlation_id:
            correlation_id = f" [{record.correlation_id}]"
        
        request_info = ""
        if hasattr(record, 'request_path') and record.request_path:
            method = getattr(record, 'request_method', '')
            request_info = f" {method} {record.request_path}"
        
        # Build the format string dynamically
        base_format = "%(asctime)s - %(name)s - %(levelname)s{}{} - %(message)s".format(
            correlation_id, request_info
        )
        self._style._fmt = base_format
        return super().format(record)


def get_log_level(environment: Optional[str] = None) -> int:
    """
    Get log level based on environment.
    
    If LOGGING_LEVEL env var is set, it takes precedence.
    Otherwise, log levels are determined by the ENVIRONMENT variable:
    - dev/development: DEBUG
    - test/testing: WARNING
    - production/prod: INFO
    - default: INFO
    
    Args:
        environment: Environment name (dev, production, test). 
                     If None, reads from ENVIRONMENT or FLASK_ENV env vars.
        
    Returns:
        Logging level constant
    """
    if environment is None:
        environment = os.getenv("ENVIRONMENT", os.getenv("FLASK_ENV", "production"))
    
    # Check if LOGGING_LEVEL is explicitly set
    level_str = os.getenv("LOGGING_LEVEL")
    if level_str:
        return getattr(logging, level_str.upper(), logging.INFO)
    
    # Default levels per environment
    env_levels = {
        "development": logging.DEBUG,
        "dev": logging.DEBUG,
        "test": logging.WARNING,
        "testing": logging.WARNING,
        "production": logging.INFO,
        "prod": logging.INFO,
    }
    
    return env_levels.get(environment.lower(), logging.INFO)


def setup_structured_logging(
    name: str = "MangroveApp",
    environment: Optional[str] = None,
    log_to_file: Optional[bool] = None,
    log_file_path: Optional[str] = None,
    log_rotation_size_mb: Optional[int] = None,
    log_rotation_backup_count: Optional[int] = None,
    log_rotation_when: Optional[str] = None,
    use_human_readable: Optional[bool] = None,
) -> logging.Logger:
    """
    Set up structured logging with JSON format, correlation IDs, and log rotation.
    
    Args:
        name: Logger name (default: "MangroveApp")
        environment: Environment name (dev, production, test). Defaults to ENVIRONMENT or FLASK_ENV env var.
        log_to_file: Whether to log to file. Defaults to LOG_TO_FILE env var (true by default).
        log_file_path: Base directory for log files. Defaults to LOG_FILE_PATH env var or 'logs'.
                       Supports local paths, S3 buckets, GCS buckets, etc.
                       Timestamp is appended to create unique files per run.
        log_rotation_size_mb: Max file size in MB before rotation. Defaults to LOG_ROTATION_SIZE_MB env var or 100MB.
        log_rotation_backup_count: Number of backup files to keep. Defaults to LOG_ROTATION_BACKUP_COUNT env var or 5.
        log_rotation_when: Time-based rotation (e.g., 'midnight', 'D', 'H'). Defaults to LOG_ROTATION_WHEN env var or None.
        use_human_readable: Use human-readable format for console (defaults to True in dev, False otherwise).
        
    Returns:
        Configured logger instance
    """
    # Get environment
    if environment is None:
        environment = os.getenv("ENVIRONMENT", os.getenv("FLASK_ENV", "production"))
    
    # Get configuration from environment or parameters
    log_to_file = log_to_file if log_to_file is not None else os.getenv("LOG_TO_FILE", "true").lower() == "true"
    log_file_path = log_file_path or os.getenv("LOG_FILE_PATH", "logs") # Default to env var if not provided
    log_rotation_size_mb = log_rotation_size_mb or int(os.getenv("LOG_ROTATION_SIZE_MB", "100"))
    log_rotation_backup_count = log_rotation_backup_count or int(os.getenv("LOG_ROTATION_BACKUP_COUNT", "5"))
    log_rotation_when = log_rotation_when or os.getenv("LOG_ROTATION_WHEN")
    
    # Determine if human-readable format should be used (dev environment)
    if use_human_readable is None:
        use_human_readable = environment.lower() in ["development", "dev"]
    
    # Create logger - ONLY for MangroveApp
    logger = logging.getLogger(name)
    log_level = get_log_level(environment)
    logger.setLevel(log_level)
    
    # CRITICAL: Prevent propagation to root logger to avoid capturing third-party logs
    logger.propagate = False
    
    # Clear any existing handlers to avoid duplicates
    logger.handlers.clear()
    
    # Create formatters
    json_formatter = StructuredJSONFormatter(service_name="mangrove-app", environment=environment)
    if use_human_readable:
        console_formatter = HumanReadableFormatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    else:
        console_formatter = json_formatter
    
    # Add correlation ID filter
    correlation_filter = CorrelationIDFilter()
    
    # Console handler (always enabled)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(console_formatter)
    console_handler.addFilter(correlation_filter)
    logger.addHandler(console_handler)
    
    # File handler (if enabled)
    if log_to_file:
        # Get the shared log file path for this application run
        # Pass log_file_path to allow overrides (e.g., different S3 buckets, GCS, etc.)
        log_file = _get_shared_log_file_path(log_file_path)
        
        # Use time-based rotation if configured, otherwise size-based rotation
        if log_rotation_when:
            # Time-based rotation
            file_handler = logging.handlers.TimedRotatingFileHandler(
                str(log_file),
                when=log_rotation_when,
                interval=1,
                backupCount=log_rotation_backup_count,
            )
        else:
            # Size-based rotation
            max_bytes = log_rotation_size_mb * 1024 * 1024
            file_handler = logging.handlers.RotatingFileHandler(
                str(log_file),
                maxBytes=max_bytes,
                backupCount=log_rotation_backup_count,
            )
        
        file_handler.setFormatter(json_formatter)
        file_handler.addFilter(correlation_filter)
        logger.addHandler(file_handler)
    
    # Log initialization message
    logger.info(
        f"Structured logging initialized - Level: {logging.getLevelName(log_level)}, "
        f"Environment: {environment}, File: {log_to_file}, "
        f"Human-readable console: {use_human_readable}"
    )
    
    return logger


def get_structured_logger(name: Optional[str] = None) -> logging.Logger:
    """
    Get a structured logger instance.
    
    If logger with the given name already exists and has handlers, returns it.
    Otherwise, creates a new logger with structured logging configured.
    
    Args:
        name: Logger name. If None, uses the calling module's name.
        
    Returns:
        Logger instance with structured logging configured
    """
    if name is None:
        import inspect
        frame = inspect.currentframe()
        if frame and frame.f_back:
            name = frame.f_back.f_globals.get('__name__', 'MangroveApp')
        else:
            name = "MangroveApp"
    
    logger = logging.getLogger(name)
    
    # If logger already has handlers, return it as-is
    if logger.handlers:
        return logger
    
    # Otherwise, set it up with structured logging
    return setup_structured_logging(name=name)



