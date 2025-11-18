# Mangrove Backtesting API

This document provides a comprehensive overview of the Mangrove Backtesting backend service, detailing its architecture, setup, and API usage. The service allows users to run historical backtests on crypto trading strategies with comprehensive performance metrics.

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
  - [Step 2: Run Backtest](#step-2-run-backtest)
  - [Step 3: Review Results](#step-3-review-results)
- [Configuration](#configuration)

---

## Project Structure

The backtesting domain is organized into a modular structure to separate concerns like API routes, business logic, and data models.

```
MangroveApp/
├── app.py                      # Main Flask application entry point
├── examples/
│   └── flask-demo.py           # Example Python client to test the API
├── data/                       # Historical market data files
│   ├── btc_coinbase_2020-01-01-00_2025-04-26-23_1HRS.csv
│   └── btc_coinbase_2020-01-01-00_2025-04-26-23_1D.csv
├── src/
│   └── MangroveApp/
│       ├── __init__.py             # Application factory
│       └── domains/
│           └── backtesting/
│               ├── __init__.py
│               ├── routes.py       # Defines all API endpoints
│               ├── services.py     # Contains all business logic
│               ├── models.py       # Data models and request/response schemas
│               └── strategy_loader.py # Strategy loading and management
└── README.md                   # This documentation file
```

---

## Setup and Running

### Prerequisites

-   Python 3.8+ and `pip`
-   Historical market data files (CSV format)
-   Strategy files (JSON format with corresponding Python sidecar modules)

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

3.  **Prepare Market Data**
    Ensure you have historical market data files in the `data/` directory. The service expects CSV files with columns:
    - `time_period_start`: Timestamp
    - `price_open`, `price_high`, `price_low`, `price_close`: OHLC data
    - `volume_traded`: Trading volume

4.  **Prepare Strategy Files**
    Create strategy JSON files in `examples/strategies/` with corresponding Python sidecar modules for custom indicators.

5.  **Run the Application**
    ```bash
    python app.py
    ```
    The Flask server will start, typically on `http://127.0.0.1:5001`.

---

## File & Function Descriptions

-   **`app.py`**: The entry point that creates and runs the Flask application.
-   **`src/MangroveApp/__init__.py`**: Uses the "Application Factory" pattern to create a Flask app instance and register all necessary API blueprints.
-   **`src/MangroveApp/domains/backtesting/routes.py`**: Defines the public HTTP API endpoints. It handles incoming requests, validates them, and calls the appropriate service functions.
-   **`src/MangroveApp/domains/backtesting/services.py`**: The core of the backtesting service. It contains all business logic, including:
    -   Loading strategies from various sources (local, remote API, GitHub, S3)
    -   Preparing market data loaders with proper preprocessing
    -   Initializing risk management and account management systems
    -   Running simulations using the SimulationRunner
    -   Computing comprehensive performance metrics
-   **`src/MangroveApp/domains/backtesting/models.py`**: Defines data models for backtest requests and results.
-   **`src/MangroveApp/domains/backtesting/strategy_loader.py`**: Handles loading strategies from different sources and registering custom indicator functions.

---

## API Usage Guide (cURL)

### Workflow Overview

The backtesting API allows you to run historical simulations of trading strategies with comprehensive performance analysis.

1.  Check service health to ensure everything is running correctly.
2.  Submit a backtest request with strategy configuration and market data.
3.  Review the detailed performance metrics and trade history.

### Step 1: Health Check

Verify that the backtesting service is running and healthy.

```bash
curl -X GET http://localhost:5001/backtesting/health
```

**Example Response:**
```json
{
  "status": "healthy",
  "service": "backtesting",
  "version": "1.0.0"
}
```

### Step 2: Run Backtest

Submit a backtest request with your strategy configuration and market data parameters.

```bash
curl -X POST http://localhost:5001/api/v1/backtesting/backtest \
  -H 'Content-Type: application/json' \
  -d '{
    "hourly_data_file": "btc_coinbase_2020-01-01-00_2025-04-26-23_1HRS.csv",
    "asset": "BTC",
    "interval": "1HRS",
    "exchange": "coinbase",
    "initial_balance": 1000000,
    "min_balance_threshold": 0.1,
    "min_trade_amount": 1000,
    "max_open_positions": 1000,
    "max_trades_per_day": 10000,
    "max_risk_per_trade": 0.01,
    "max_units_per_trade": 100000,
    "max_trade_amount": 100000,
    "volatility_window": 24,
    "target_volatility": 0.02,
    "volatility_mode": "stddev",
    "enable_volatility_adjustment": false,
    "cooldown_bars": 24,
    "daily_momentum_limit": 3,
    "weekly_momentum_limit": 3
  }'
```

**Example Response:**
```json
{
  "success": true,
  "metrics": {
    "starting_balance": 1000000,
    "ending_balance": 1058185.37,
    "num_days": 218,
    "annual_return": 9.93,
    "avg_daily_return": 0.0265,
    "irr_annualized": 9.93,
    "irr_daily": 0.0259,
    "sharpe_ratio": 1.49,
    "sortino_ratio": 0.79,
    "max_drawdown": 67.36,
    "max_drawdown_duration": 94,
    "win_rate": 68.97,
    "total_trades": 29
  },
  "execution_time_seconds": 0.71,
  "trade_count": 29,
  "strategy_names": ["sma_cross"]
}
```

### Step 3: Review Results

The backtest response includes comprehensive performance metrics:

- **Returns**: Annual return, daily return, IRR
- **Risk Metrics**: Maximum drawdown, Sharpe ratio, Sortino ratio
- **Trade Statistics**: Total trades, win rate
- **Execution Info**: Processing time, strategies used

---

## Configuration

The backtesting service uses the following key parameters:

### Market Data Configuration
- **`hourly_data_file`**: Path to CSV file with hourly OHLCV data (relative to project root)
- **`asset`**: Asset symbol (e.g., "BTC", "ETH") - uppercase
- **`interval`**: Time interval (e.g., "1HRS", "1D")
- **`exchange`**: Exchange name (e.g., "coinbase", "binance")

### Account Management
- **`initial_balance`**: Starting capital for the backtest (float)
- **`min_balance_threshold`**: Minimum balance to maintain (float)
- **`min_trade_amount`**: Minimum trade size (float)

### Risk Management
- **`max_open_positions`**: Maximum number of concurrent positions (int)
- **`max_trades_per_day`**: Daily trade limit (int)
- **`max_risk_per_trade`**: Maximum risk per individual trade (float, e.g., 0.01 = 1%)
- **`max_units_per_trade`**: Maximum units per trade (float)
- **`max_trade_amount`**: Maximum trade amount in dollars (float)
- **`volatility_window`**: Window for volatility calculations (int, hours)
- **`target_volatility`**: Target portfolio volatility (float)
- **`volatility_mode`**: Volatility calculation method ("stddev" or other)
- **`enable_volatility_adjustment`**: Whether to adjust trading based on volatility (boolean)
- **`cooldown_bars`**: Cooldown period between trades (int, bars)
- **`daily_momentum_limit`**: Daily momentum limit (float)
- **`weekly_momentum_limit`**: Weekly momentum limit (float)

### Strategy Loading
- Strategies are loaded from `USER_STRATEGIES_DIRECTORY` environment variable
- Specify which strategies to run with optional `strategy_names` parameter (array of strings)
