# Backtesting API - CURL Test Examples

This document provides curl commands to test the backtesting API endpoints. The backtesting service is a Flask-RESTX API that follows a function-based service pattern.

## API Endpoint

```
POST http://localhost:5001/api/v1/backtesting/backtest
```

## Prerequisites

- API server must be running: `docker-compose up -d`
- Market data CSV file at: `data/btc_coinbase_2020-01-01-00_2025-04-26-23_1HRS.csv`
- Strategies are loaded from `USER_STRATEGIES_DIRECTORY` environment variable (default: `examples/strategies`)

## Basic Backtest Request (All Strategies)

Run a backtest with all available strategies:

```bash
curl -X POST http://localhost:5001/api/v1/backtesting/backtest \
  -H "Content-Type: application/json" \
  -d '{
    "hourly_data_file": "data/btc_coinbase_2020-01-01-00_2025-04-26-23_1HRS.csv",
    "asset": "BTC",
    "interval": "1HRS",
    "exchange": "coinbase",
    "initial_balance": 1000000.0,
    "min_balance_threshold": 0.1,
    "min_trade_amount": 1000.0,
    "max_open_positions": 1000,
    "max_trades_per_day": 10000,
    "max_risk_per_trade": 0.01,
    "max_units_per_trade": 100000.0,
    "max_trade_amount": 100000.0,
    "volatility_window": 24,
    "target_volatility": 0.02,
    "volatility_mode": "stddev",
    "enable_volatility_adjustment": false,
    "cooldown_bars": 24,
    "daily_momentum_limit": 3.0,
    "weekly_momentum_limit": 3.0
  }'
```

## Expected Success Response

HTTP Status: 200 OK

```json
{
  "success": true,
  "metrics": {
    "total_trades": 45,
    "winning_trades": 28,
    "losing_trades": 17,
    "win_rate": 0.622,
    "total_profit": 15234.50,
    "profit_factor": 1.85,
    "sharpe_ratio": 1.23,
    "max_drawdown": 0.085,
    "return_pct": 0.1523
  },
  "execution_time_seconds": 23.456,
  "trade_count": 45,
  "strategy_names": ["strategy_1", "strategy_2"]
}
```

## Test Case: Run Specific Strategies Only

```bash
curl -X POST http://localhost:5001/api/v1/backtesting/backtest \
  -H "Content-Type: application/json" \
  -d '{
    "hourly_data_file": "data/btc_coinbase_2020-01-01-00_2025-04-26-23_1HRS.csv",
    "asset": "BTC",
    "interval": "1HRS",
    "exchange": "coinbase",
    "initial_balance": 1000000.0,
    "min_balance_threshold": 0.1,
    "min_trade_amount": 1000.0,
    "max_open_positions": 1000,
    "max_trades_per_day": 10000,
    "max_risk_per_trade": 0.01,
    "max_units_per_trade": 100000.0,
    "max_trade_amount": 100000.0,
    "volatility_window": 24,
    "target_volatility": 0.02,
    "volatility_mode": "stddev",
    "enable_volatility_adjustment": false,
    "cooldown_bars": 24,
    "daily_momentum_limit": 3.0,
    "weekly_momentum_limit": 3.0,
    "strategy_names": ["strategy_1", "strategy_2"]
  }'
```

## Test Case: Missing Required Fields

```bash
curl -X POST http://localhost:5001/api/v1/backtesting/backtest \
  -H "Content-Type: application/json" \
  -d '{
    "hourly_data_file": "data/btc_coinbase_2020-01-01-00_2025-04-26-23_1HRS.csv",
    "asset": "BTC"
  }'
```

Expected Response (HTTP 400):

```json
{
  "error": "VALIDATION_ERROR",
  "message": "Missing required fields: interval, exchange, initial_balance, ...",
  "code": "MISSING_FIELD",
  "status_code": 400
}
```

## Test Case: Invalid Data File Path

```bash
curl -X POST http://localhost:5001/api/v1/backtesting/backtest \
  -H "Content-Type: application/json" \
  -d '{
    "hourly_data_file": "data/nonexistent_file.csv",
    "asset": "ETH",
    "interval": "1HRS",
    "exchange": "kraken",
    "initial_balance": 50000.0,
    "min_balance_threshold": 500.0,
    "min_trade_amount": 50.0,
    "max_open_positions": 3,
    "max_trades_per_day": 5,
    "max_risk_per_trade": 0.01,
    "max_units_per_trade": 5.0,
    "max_trade_amount": 25000.0,
    "volatility_window": 15,
    "target_volatility": 0.015,
    "volatility_mode": "rolling",
    "enable_volatility_adjustment": true,
    "cooldown_bars": 3,
    "daily_momentum_limit": 0.03,
    "weekly_momentum_limit": 0.08
  }'
```

Expected Response (HTTP 500):

```json
{
  "error": "INTERNAL_ERROR",
  "message": "Backtest failed: [Errno 2] No such file or directory: 'data/nonexistent_file.csv'",
  "code": "SERVICE_ERROR",
  "status_code": 500
}
```

## Test Case: Empty Request Body

```bash
curl -X POST http://localhost:5001/api/v1/backtesting/backtest \
  -H "Content-Type: application/json" \
  -d '{}'
```

Expected Response (HTTP 400):

```json
{
  "error": "VALIDATION_ERROR",
  "message": "Missing required fields: hourly_data_file, asset, interval, exchange, ...",
  "code": "MISSING_FIELD",
  "status_code": 400
}
```

## Test Case: Conservative Risk Configuration

```bash
curl -X POST http://localhost:5001/api/v1/backtesting/backtest \
  -H "Content-Type: application/json" \
  -d '{
    "hourly_data_file": "data/btc_coinbase_2020-01-01-00_2025-04-26-23_1HRS.csv",
    "asset": "BTC",
    "interval": "1HRS",
    "exchange": "coinbase",
    "initial_balance": 100000.0,
    "min_balance_threshold": 1000.0,
    "min_trade_amount": 100.0,
    "max_open_positions": 2,
    "max_trades_per_day": 5,
    "max_risk_per_trade": 0.005,
    "max_units_per_trade": 1.0,
    "max_trade_amount": 5000.0,
    "volatility_window": 30,
    "target_volatility": 0.01,
    "volatility_mode": "stddev",
    "enable_volatility_adjustment": true,
    "cooldown_bars": 48,
    "daily_momentum_limit": 1.0,
    "weekly_momentum_limit": 2.0
  }'
```

## Test Case: Aggressive Risk Configuration

```bash
curl -X POST http://localhost:5001/api/v1/backtesting/backtest \
  -H "Content-Type: application/json" \
  -d '{
    "hourly_data_file": "data/btc_coinbase_2020-01-01-00_2025-04-26-23_1HRS.csv",
    "asset": "BTC",
    "interval": "1HRS",
    "exchange": "coinbase",
    "initial_balance": 10000.0,
    "min_balance_threshold": 100.0,
    "min_trade_amount": 50.0,
    "max_open_positions": 10,
    "max_trades_per_day": 20,
    "max_risk_per_trade": 0.05,
    "max_units_per_trade": 100.0,
    "max_trade_amount": 5000.0,
    "volatility_window": 12,
    "target_volatility": 0.05,
    "volatility_mode": "stddev",
    "enable_volatility_adjustment": false,
    "cooldown_bars": 1,
    "daily_momentum_limit": 5.0,
    "weekly_momentum_limit": 10.0
  }'
```

## Testing with jq (Pretty-Print JSON)

If you have `jq` installed, you can pretty-print the response:

```bash
curl -X POST http://localhost:5001/api/v1/backtesting/backtest \
  -H "Content-Type: application/json" \
  -d '{...}' | jq .
```

## Testing with Insomnia or Postman

1. Create a new POST request to `http://localhost:5001/api/v1/backtesting/backtest`
2. Set header: `Content-Type: application/json`
3. Copy one of the request bodies above into the request body
4. Send and inspect the response

## Response Field Reference

| Field | Type | Description |
|-------|------|-------------|
| success | boolean | Whether backtest completed successfully |
| metrics | object | Performance metrics (see below) |
| execution_time_seconds | float | Total time to run backtest in seconds |
| trade_count | integer | Number of trades executed |
| strategy_names | array | List of strategy names that were run |
| error | string | Error message if success=false |

### Metrics Object Fields

| Field | Type | Description |
|-------|------|-------------|
| total_trades | integer | Total number of trades |
| winning_trades | integer | Number of winning trades |
| losing_trades | integer | Number of losing trades |
| win_rate | float | Percentage of winning trades (0-1) |
| total_profit | float | Total profit/loss in currency |
| profit_factor | float | Ratio of gross profit to gross loss |
| sharpe_ratio | float | Risk-adjusted return metric |
| max_drawdown | float | Maximum peak-to-trough decline |
| return_pct | float | Total return percentage |

## Error Response Codes

| Code | Status | Description |
|------|--------|-------------|
| VALIDATION_ERROR | 400 | Missing or invalid request fields |
| INVALID_REQUEST | 400 | Malformed JSON or invalid data types |
| MISSING_FIELD | 400 | Required field is missing |
| SERVICE_ERROR | 500 | Backtest execution failed |
| INTERNAL_ERROR | 500 | Unexpected server error |
| UNEXPECTED_ERROR | 500 | Unhandled exception |

## Architecture Notes

The backtesting API follows a **function-based service pattern** (like ai_copilot):

- **routes.py**: HTTP layer - handles request validation, response formatting, error handling
- **services.py**: Business logic - `run_backtest()` function orchestrates the backtest
  - Loads strategies from `USER_STRATEGIES_DIRECTORY` (env variable)
  - Filters by `strategy_names` if provided
  - Runs simulation with SimulationRunner
  - Computes metrics
- **SimulationRunner**: Internal helper class for stepping through market data with multi-timeframe support
- **domain_models/requests.py**: Request model with all configuration parameters

This design provides:
- Clean separation of concerns
- Testability through function-based services
- Flask-RESTX API standards compliance  
- Proper error handling and logging
- Simple, straightforward API that mirrors `examples/main.py`
