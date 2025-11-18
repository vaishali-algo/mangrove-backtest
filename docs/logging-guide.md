# MangroveApp Logging Guide

## Overview

MangroveApp uses a clean, unified structured logging system that writes JSON-formatted logs to the project root's `logs/` directory. The system is designed to:

- Only log MangroveApp modules (no third-party library pollution)
- Output JSON format for ELK stack compatibility
- Support correlation IDs and request metadata (when Flask context is available)
- Provide human-readable console output in development
- Rotate log files based on size (100MB default, keep 5 backups)

## Quick Start

### Initialize logging in your application

```python
from MangroveApp.utils.structured_logger import setup_structured_logging

# In your main application
logger = setup_structured_logging("MangroveApp", environment="dev")
logger.info("Application started")
```

### Get a logger in any module

```python
from MangroveApp.utils.structured_logger import get_structured_logger

logger = get_structured_logger(__name__)
logger.info("Something happened")
logger.debug("Debug information")
logger.warning("A warning")
logger.error("An error occurred")
```

## Key Features

### 1. **JSON Format Output (Production)**
Logs are stored as JSON for ELK stack compatibility:

```json
{
  "timestamp": "2025-11-04T19:52:17.967556Z",
  "level": "INFO",
  "logger": "MangroveApp.domains.managers.account_manager",
  "message": "Account initialized",
  "service": "mangrove-app",
  "environment": "dev"
}
```

### 2. **Human-Readable Console (Development)**
In development environments, console output is clean and readable:

```
2025-11-04 19:52:17,967 - MangroveApp - INFO - Account initialized
```

### 3. **Correlation IDs (Flask Context)**
When Flask context is available, logs include request metadata:

```json
{
  "timestamp": "2025-11-04T19:52:17.967556Z",
  "level": "INFO",
  "logger": "MangroveApp.domains.managers.account_manager",
  "message": "Processing user request",
  "correlation_id": "abc-123-def",
  "request_path": "/api/accounts",
  "request_method": "POST",
  "service": "mangrove-app",
  "environment": "dev"
}
```

### 4. **Extra Fields**
Pass custom fields to logs using the `extra` parameter:

```python
logger.info("User action", extra={"user_id": 123, "action": "login"})
```

Output will include:
```json
{
  "timestamp": "...",
  "level": "INFO",
  "logger": "...",
  "message": "User action",
  "user_id": 123,
  "action": "login",
  "service": "mangrove-app",
  "environment": "dev"
}
```

### 5. **Exception Logging**
Exceptions are automatically captured with traceback:

```python
try:
    risky_operation()
except Exception as e:
    logger.error("Operation failed", exc_info=True)
```

Output includes:
```json
{
  "timestamp": "...",
  "level": "ERROR",
  "message": "Operation failed",
  "exception": {
    "type": "ValueError",
    "message": "Invalid value",
    "traceback": [...]
  }
}
```

## Configuration

### Environment Variables

- `ENVIRONMENT` or `FLASK_ENV`: Set to `dev`, `development`, `test`, or `production`
  - Dev: DEBUG level, human-readable console
  - Test: WARNING level
  - Production: INFO level, JSON console output
  - Default: production

- `LOG_TO_FILE`: Whether to write to file (default: `true`)
- `LOGGING_LEVEL`: Override log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
- `LOG_ROTATION_SIZE_MB`: Max file size before rotation (default: 100)
- `LOG_ROTATION_BACKUP_COUNT`: Number of backup files to keep (default: 5)

### Programmatic Configuration

```python
from MangroveApp.utils.structured_logger import setup_structured_logging

logger = setup_structured_logging(
    name="MyApp",
    environment="dev",
    log_to_file=True,
    log_rotation_size_mb=50,
    log_rotation_backup_count=3,
    use_human_readable=True
)
```

## Log File Location

All logs are written to: `<project-root>/logs/app-YYYY-MM-DD-HH-MM-SS.log`

Example:
- `/Users/darrahts/Library/CloudStorage/.../MangroveApp/logs/app-2025-11-04-19-57-46.log`

**Important: One log file per application run**

All MangroveApp loggers (across all modules) share the same log file. The log file is created with a timestamp on the first call to `setup_structured_logging()` and then **all subsequent loggers reuse this same file**. This ensures all application logs are consolidated in one place.

Each application run creates a new timestamped log file.

## Best Practices

### ✅ DO

```python
# Use module-specific loggers
logger = get_structured_logger(__name__)

# Log with appropriate levels
logger.debug("Detailed diagnostic info")
logger.info("General informational message")
logger.warning("Something unexpected")
logger.error("An error occurred")

# Include context in extra fields
logger.info("Trade executed", extra={
    "trade_id": trade.id,
    "symbol": trade.symbol,
    "quantity": trade.quantity
})

# Log exceptions properly
try:
    process_data()
except Exception as e:
    logger.error("Failed to process data", exc_info=True)
```

### ❌ DON'T

```python
# Don't use root logger
import logging
logging.info("Bad!")  # This could pollute third-party logs

# Don't call reinitialize_all_loggers()
# This function was removed - it caused third-party log pollution

# Don't use print() for important info
print("Debug message")  # Use logger.debug() instead

# Don't manually instantiate formatters
from MangroveApp.utils.structured_logger import setup_structured_logging  # Use this
```

## Troubleshooting

### No logs appearing in file
1. Check that `LOG_TO_FILE=true` in your environment
2. Verify the `logs/` directory exists in project root
3. Check file permissions: `ls -la logs/`
4. Ensure logger is initialized before logging: `setup_structured_logging()`

### Too much console output
This usually means a non-MangroveApp logger is getting handlers. Don't call `reinitialize_all_loggers()`.

### Wrong log file location
Make sure you're looking in `<project-root>/logs/`, not `examples/logs/`.

## Module Structure

- `StructuredJSONFormatter`: Formats logs as JSON with ELK stack fields
- `HumanReadableFormatter`: Formats logs for human reading (dev environments)
- `CorrelationIDFilter`: Adds Flask context (correlation ID, request metadata)
- `setup_structured_logging()`: Initialize logger for an application
- `get_structured_logger()`: Get logger for a module (lazy initialization)
- `get_log_level()`: Determine log level based on environment

## Examples

### Example 1: Application Startup

```python
from dotenv import load_dotenv
from MangroveApp.utils.structured_logger import setup_structured_logging
import os

load_dotenv()
logger = setup_structured_logging("MangroveApp", environment=os.getenv("ENVIRONMENT", "dev"))
logger.info("Application started", extra={"version": "1.0.0"})
```

### Example 2: Module Usage

```python
from MangroveApp.utils.structured_logger import get_structured_logger

logger = get_structured_logger(__name__)

class AccountManager:
    def __init__(self):
        logger.debug("Initializing AccountManager")
    
    def process_account(self, account_id):
        logger.info("Processing account", extra={"account_id": account_id})
        try:
            # Process account
            logger.info("Account processed successfully", extra={"account_id": account_id})
        except Exception as e:
            logger.error("Failed to process account", exc_info=True)
```

### Example 3: With Flask Context

```python
@app.before_request
def set_correlation_id():
    from flask import g
    g.correlation_id = request.headers.get('X-Correlation-ID', uuid.uuid4().hex)

@app.route('/api/accounts')
def get_accounts():
    logger.info("Fetching accounts")  # Includes correlation_id, request_path, request_method
    return {"accounts": [...]}
```
