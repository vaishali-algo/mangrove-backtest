# Indicators Domain

The Indicators domain manages trading signals and technical indicators used throughout the trading system.

## Overview

This domain provides:
- Signal discovery and metadata
- Signal evaluation against market data
- Parameter validation
- REST API for signal management

## Architecture

```
indicators/
├── registry.py                    # Global RuleRegistry for signal registration
├── signals.py                     # Core signal functions with metadata
├── signal_interface.py            # Abstract base class for strategies
├── services.py                    # Service functions (list, get, evaluate, validate)
├── routes.py                      # Flask-RESTX endpoints
├── domain_models/
│   ├── entities.py               # Signal, SignalMetadata (SignalParameter removed)
│   ├── requests.py               # EvaluateSignalRequest, ValidateSignalParamsRequest
│   └── responses.py              # Response models
├── db.py                         # SignalDataLayer (database operations for signal bank)
├── exceptions.py                 # Signal domain exceptions
└── README.md                      # This file
```

## Core Concepts

### RuleRegistry

Global registry for signal functions. Signals are registered using the `@RuleRegistry.register` decorator:

```python
@RuleRegistry.register("is_above_sma")
def is_above_sma(df: pd.DataFrame, period: int) -> bool:
    # Signal implementation
    pass
```

### Signal Metadata

Each signal defines metadata following the `signal_spec.json` contract:

```python
SIGNALS_METADATA = {
    "signal_name": {
        "rule_name": "signal_name",
        "description": "What the signal does",
        "requires": ["Close"],  # Required DataFrame columns
        "min_history": 1,       # Minimum bars needed
        "params": {
            "param_name": {
                "type": "int",
                "description": "Parameter description",
                "min": 1,
                "max": 1000,
                "optional": false
            }
        }
    }
}
```

### SignalInterface

Abstract base class that strategies implement:

```python
class SignalInterface(ABC):
    @abstractmethod
    def generate_entry_signal(self, market_data_window):
        pass
    
    @abstractmethod
    def generate_exit_signal(self, position, market_data_window):
        pass
```

## Available Signals

### is_above_sma
Checks if the current price is above the Simple Moving Average.

**Parameters:**
- `period` (int, 1-1000): SMA period in bars

**Returns:** True if current close > SMA, False otherwise

### sma_cross_entry
Detects when fast SMA crosses above slow SMA (bullish entry signal).

**Parameters:**
- `fast` (int, 1-500): Fast SMA period
- `slow` (int, 1-1000): Slow SMA period

**Returns:** True if bullish crossover detected, False otherwise

### sma_cross_exit
Detects when fast SMA crosses below slow SMA (bearish exit signal).

**Parameters:**
- `fast` (int, 1-500): Fast SMA period
- `slow` (int, 1-1000): Slow SMA period

**Returns:** True if bearish crossover detected, False otherwise

## Service Layer

### list_signals(limit: int = 50, offset: int = 0)
Returns all available signals with metadata (built-in + database).

**Parameters:**
- `limit`: Maximum number of signals to return (default: 50)
- `offset`: Pagination offset (default: 0)

**Returns:** Dictionary with `signals` list, `total`, `limit`, `offset`

### get_signal(name: str)
Returns metadata for a specific signal. Checks built-in signals first, then database.

**Parameters:**
- `name`: Signal name

**Returns:** Signal detail dictionary

**Raises:**
- `SignalNotFoundError`: If signal is not found in either location

### evaluate_signal(name: str, market_data: List[Dict], parameters: Dict)
Evaluates a signal against market data.

**Parameters:**
- `name`: Signal name
- `market_data`: List of market data bars (dictionaries with OHLCV data)
- `parameters`: Dictionary of signal parameters

**Returns:** Dictionary with `success` and `result` fields

### validate_signal_params(name: str, parameters: Dict)
Validates parameters for a signal.

**Parameters:**
- `name`: Signal name
- `parameters`: Dictionary of parameters to validate

**Returns:** Dictionary with `valid` boolean and `errors` list

### search_signals(query: str, search_type: str = "name", limit: int = 50, offset: int = 0)
Search signals in the database by name, parameters, or keywords.

**Parameters:**
- `query`: Search query string
- `search_type`: Type of search - "name", "params", or "keywords" (default: "name")
- `limit`: Maximum results (default: 50)
- `offset`: Pagination offset (default: 0)

**Returns:** Dictionary with `signals` list, `total`, `limit`, `offset`, `search_type`

## REST API

See `/docs/indicators-api.md` for complete API documentation with curl examples.
See `/docs/signal-validation-api.md` for signal validation endpoint documentation.

### Discovery & Management Endpoints

- `GET /api/v1/indicators/signals` - List all signals (with pagination: `?limit=50&offset=0`)
- `GET /api/v1/indicators/signals/{name}` - Get signal details
- `POST /api/v1/indicators/signals` - Create signal (with auto-validation)
- `POST /api/v1/indicators/signals/search` - Search signals by name, params, or keywords

### Evaluation Endpoints

- `POST /api/v1/indicators/signals/{name}/evaluate` - Evaluate signal
- `POST /api/v1/indicators/signals/{name}/validate-params` - Validate parameters

### Validation Endpoints (Story 4.3)

- `POST /api/v1/indicators/signals/validate-syntax` - Test syntax only
- `POST /api/v1/indicators/signals/validate-metadata` - Test metadata matching
- `POST /api/v1/indicators/signals/validate-execution` - Test execution
- `POST /api/v1/indicators/signals/validate-trades` - Test trade signals
- `POST /api/v1/indicators/signals/validate` - Full validation (all checks)

## Signal Bank (Database-Backed Signals)

Signals can be stored in the database via the `SignalDataLayer` class. The signal bank supports:
- Global signals (shared across all organizations)
- Immutable signals (no update operations)
- Signal discovery and search
- Dynamic loading into `SIGNALS_METADATA` on app startup

### SignalDataLayer

The `SignalDataLayer` class provides database operations:
- `create_signal()` - Create a new signal
- `get_signal_by_name()` - Retrieve signal by name
- `get_signal_by_id()` - Retrieve signal by ID
- `list_signals(limit, offset)` - List all signals with pagination
- `search_signals(query, search_type, limit, offset)` - Search by name, params, or keywords
- `delete_signal()` - Delete a signal
- `load_all_signals()` - Load all signals for metadata initialization

**Note:** `SignalDataLayer` is integrated into the service layer (`services.py`) and used by all API endpoints.

### Signal Loading

On application startup, `load_signals_metadata()` is called to:
1. Initialize `SIGNALS_METADATA` with built-in default signals
2. Load all signals from database via `SignalDataLayer.load_all_signals()`
3. Override defaults with database signals (if available)
4. Fall back to defaults if database is unavailable

## Future Enhancements

- Signal composition (combine multiple signals)
- Backtesting with specific signals
- Signal performance analytics
- Signal versioning and deprecation
- Signal performance tracking and optimization suggestions


