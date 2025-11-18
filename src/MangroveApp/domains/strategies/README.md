# Mangrove Strategies API

This document provides a comprehensive overview of the Mangrove Strategies backend service, detailing its architecture, setup, and API usage. The service allows users to create, manage, and validate crypto trading strategies with support for custom indicators and multiple data sources.

---

## Table of Contents

- [Project Structure](#project-structure)
- [Setup and Running](#setup-and-running)
  - [Prerequisites](#prerequisites)
  - [Installation Steps](#installation-steps)
- [File & Function Descriptions](#file--function-descriptions)
- [API Usage Guide (cURL)](#api-usage-guide-curl)
  - [Workflow Overview](#workflow-overview)
  - [Step 1: Health Check](#step-1-health-check)
  - [Step 2: Create a Strategy](#step-2-create-a-strategy)
  - [Step 3: List Strategies](#step-3-list-strategies)
  - [Step 4: Get Strategy Details](#step-4-get-strategy-details)
  - [Step 5: Validate Strategy](#step-5-validate-strategy)
  - [Step 6: Delete Strategy](#step-6-delete-strategy)
- [Strategy Configuration](#strategy-configuration)
- [Custom Indicators](#custom-indicators)

---

## Project Structure

The strategies domain is organized into a modular structure to separate concerns like API routes, business logic, and strategy management.

```
MangroveApp/
├── app.py                      # Main Flask application entry point
├── examples/
│   ├── flask-demo.py           # Example Python client to test the API
│   └── strategies/             # Example strategy files
│       ├── example_strategy.json
│       ├── example_strategy.py
│       ├── sma_cross.json
│       └── sma_cross.py
├── src/
│   └── MangroveApp/
│       ├── __init__.py             # Application factory
│       ├── domains/
│       │   └── strategies/
│       │       ├── __init__.py
│       │       ├── routes.py       # Defines all API endpoints
│       │       ├── services.py     # Contains all business logic
│       │       ├── models.py       # Data models and request/response schemas
│       │       ├── strategy.py     # Strategy class implementation
│       │       └── strategy_schema.json # JSON schema for validation
│       └── domains/indicators/
│           ├── signals.py          # Default indicator functions
│           └── registry.py         # Indicator registry system
└── README.md                   # This documentation file
```

---

## Setup and Running

### Prerequisites

-   Python 3.8+ and `pip`
-   Strategy files directory (JSON + Python sidecar modules)
-   Access to strategy data sources (local files, remote APIs, GitHub, S3)

### Installation Steps

1.  **Clone the Repository**
    ```bash
    git clone <your-repo-url>
    cd MangroveApp
    ```

2.  **Install Dependencies**
    ```bash
    pip install -r requirements.txt
    ```

3.  **Prepare Strategy Files**
    Create strategy JSON files in `examples/strategies/` with corresponding Python sidecar modules for custom indicators.

4.  **Run the Application**
    ```bash
    python app.py
    ```
    The Flask server will start, typically on `http://127.0.0.1:5001`.

---

## File & Function Descriptions

-   **`app.py`**: The entry point that creates and runs the Flask application.
-   **`src/MangroveApp/__init__.py`**: Uses the "Application Factory" pattern to create a Flask app instance and register all necessary API blueprints.
-   **`src/MangroveApp/domains/strategies/routes.py`**: Defines the public HTTP API endpoints. It handles incoming requests, validates them, and calls the appropriate service functions.
-   **`src/MangroveApp/domains/strategies/services.py`**: The core of the strategies service. It contains all business logic, including:
    -   Loading strategies from various sources (local, remote API, GitHub, S3)
    -   Saving strategies to different destinations
    -   Validating strategy configurations
    -   Managing strategy metadata and lifecycle
-   **`src/MangroveApp/domains/strategies/models.py`**: Defines data models for strategy requests and responses.
-   **`src/MangroveApp/domains/strategies/strategy.py`**: Core Strategy class that implements the SignalInterface for trading logic.
-   **`src/MangroveApp/domains/strategies/strategy_schema.json`**: JSON schema for validating strategy configurations.

---

## API Usage Guide (cURL)

### Workflow Overview

The strategies API allows you to create, manage, and validate trading strategies with support for custom indicators and multiple data sources.

1.  Check service health to ensure everything is running correctly.
2.  Create or load strategies with custom indicators.
3.  List and manage existing strategies.
4.  Validate strategy configurations.
5.  Delete strategies when no longer needed.

### Step 1: Health Check

Verify that the strategies service is running and healthy.

```bash
curl -X GET http://localhost:5001/strategies/health
```

**Example Response:**
```json
{
  "status": "healthy",
  "service": "strategies",
  "version": "1.0.0"
}
```

### Step 2: Create a Strategy

Create a new strategy with entry and exit rules.

```bash
curl -X POST http://localhost:5001/strategies/strategies \
  -H 'Content-Type: application/json' \
  -d '{
    "name": "sma_cross",
    "asset": "BTC",
    "exchange": "COINBASE",
    "rules": {
      "entry": [
        {
          "type": "sma_cross_entry",
          "timeframe": "1HR",
          "params": {
            "fast": 18,
            "slow": 48
          }
        },
        {
          "type": "is_above_sma",
          "timeframe": "1D",
          "params": {
            "period": 20
          }
        }
      ],
      "exit": [
        {
          "type": "sma_cross_exit",
          "timeframe": "1HR",
          "params": {
            "fast": 18,
            "slow": 48
          }
        }
      ]
    },
    "stop_loss_pct": 0.05,
    "reward_factor": 1,
    "source_type": "local",
    "source_config": {
      "path": "examples/strategies"
    }
  }'
```

**Example Response:**
```json
{
  "success": true,
  "strategy": {
    "name": "sma_cross",
    "asset": "BTC",
    "exchange": "COINBASE",
    "stop_loss_pct": 0.05,
    "reward_factor": 1,
    "source_type": "local",
    "created_at": "2025-09-13T23:01:34.341487"
  },
  "message": "Strategy created successfully"
}
```

### Step 3: List Strategies

Get a list of all available strategies from a specific source.

```bash
curl -X GET "http://localhost:5001/strategies/strategies?source_type=local&source_config=%7B%22path%22%3A%22examples/strategies%22%7D"
```

**Example Response:**
```json
{
  "success": true,
  "strategies": [
    {
      "name": "sma_cross",
      "asset": "BTC",
      "exchange": "COINBASE",
      "stop_loss_pct": 0.05,
      "reward_factor": 1,
      "created_at": "2025-09-13T23:01:34.341487"
    },
    {
      "name": "example_strategy",
      "asset": "ETH",
      "exchange": "COINBASE",
      "stop_loss_pct": 0.02,
      "reward_factor": 2,
      "created_at": "2025-09-13T22:45:12.123456"
    }
  ],
  "count": 2
}
```

### Step 4: Get Strategy Details

Retrieve detailed information about a specific strategy.

```bash
curl -X GET http://localhost:5001/strategies/strategies/sma_cross
```

**Example Response:**
```json
{
  "success": true,
  "strategy": {
    "name": "sma_cross",
    "asset": "BTC",
    "exchange": "COINBASE",
    "rules": {
      "entry": [...],
      "exit": [...]
    },
    "stop_loss_pct": 0.05,
    "reward_factor": 1,
    "created_at": "2025-09-13T23:01:34.341487",
    "updated_at": "2025-09-13T23:01:34.341492"
  }
}
```

### Step 5: Validate Strategy

Validate a strategy configuration without saving it.

```bash
curl -X POST http://localhost:5001/strategies/strategies/validate \
  -H 'Content-Type: application/json' \
  -d '{
    "name": "test_strategy",
    "asset": "BTC",
    "exchange": "COINBASE",
    "rules": {
      "entry": [
        {
          "type": "sma_cross_entry",
          "timeframe": "1HR",
          "params": {
            "fast": 10,
            "slow": 20
          }
        }
      ],
      "exit": []
    },
    "stop_loss_pct": 0.05,
    "reward_factor": 1
  }'
```

**Example Response:**
```json
{
  "success": true,
  "valid": true,
  "message": "Strategy configuration is valid"
}
```

### Step 6: Delete Strategy

Remove a strategy from the system.

```bash
curl -X DELETE http://localhost:5001/strategies/strategies/sma_cross
```

**Example Response:**
```json
{
  "success": true,
  "message": "Strategy deleted successfully"
}
```

---

## Strategy Configuration

### Basic Strategy Structure

```json
{
  "name": "strategy_name",
  "asset": "BTC",
  "exchange": "COINBASE",
  "rules": {
    "entry": [
      {
        "type": "indicator_name",
        "timeframe": "1HR",
        "params": {
          "param1": "value1",
          "param2": "value2"
        }
      }
    ],
    "exit": [
      {
        "type": "indicator_name",
        "timeframe": "1HR",
        "params": {
          "param1": "value1"
        }
      }
    ]
  },
  "stop_loss_pct": 0.05,
  "reward_factor": 1
}
```

### Supported Timeframes
- `1HR` - 1 hour
- `1D` - 1 day
- `4HR` - 4 hours
- `1W` - 1 week

### Risk Management Parameters
- **`stop_loss_pct`**: Stop loss percentage (0.001 to 1.0)
- **`reward_factor`**: Risk-reward ratio multiplier

---

## Custom Indicators

### Default Indicators

The system includes several built-in indicators:

- **`sma_cross_entry`**: Detects when fast SMA crosses above slow SMA (bullish entry)
- **`sma_cross_exit`**: Detects when fast SMA crosses below slow SMA (bearish exit)
- **`is_above_sma`**: Checks if current price is above SMA

### Creating Custom Indicators

1. **Create a Python sidecar module** (e.g., `my_strategy.py`) alongside your JSON file
2. **Import the default indicators**:
   ```python
   from MangroveApp.domains.indicators.signals import *
   ```
3. **Register your custom indicators**:
   ```python
   @RuleRegistry.register("my_custom_indicator")
   def my_custom_indicator(df: pd.DataFrame, param1: int, param2: float) -> bool:
       # Your indicator logic here
       return True  # or False based on your conditions
   ```

### Indicator Function Requirements

- Must accept `df: pd.DataFrame` as the first parameter
- Additional parameters should be typed (int, float, str, bool)
- Must return a boolean value
- Use `@RuleRegistry.register("indicator_name")` decorator

### Data Access

The `df` parameter contains OHLCV data with columns:
- `Open`, `High`, `Low`, `Close`, `Volume`
- `timestamp` for time-based operations
- `Asset`, `Exchange` for asset identification
