# Standard Domain Structure

This document defines the standard architectural pattern for all domains within the MangroveApp service. Adhering to this structure ensures consistency, maintainability, and clear separation of concerns across the application.

## Current Domain Structure

The following domains are currently active in MangroveApp:

1. **ai_copilot** - Conversation management and AI workflow orchestration
2. **backtesting** - Historical backtest execution and metrics
3. **strategies** - Strategy management and loading
4. **indicators** - Signal and indicator library
5. **managers** - Shared infrastructure (account, risk, trade management + trading_system)
6. **positions** - Position and order management

Removed domains (intentionally deleted):
- **users** - User management (moved to parent application)
- **wallets** - Wallet management (moved to parent application)

## Directory Structure

Each domain within `src/MangroveApp/domains/` must follow the structure outlined below.

```
src/MangroveApp/domains/<domain_name>/
├── __init__.py
├── routes.py
├── services.py
├── exceptions.py
├── domain_models/
│   ├── __init__.py
│   ├── entities.py
│   ├── requests.py
│   └── responses.py
└── db.py
```

### Component Descriptions

#### `routes.py`
- **Purpose:** Defines the API endpoints for the domain using Flask-RESTX.
- **Responsibilities:**
  - Maps HTTP methods (GET, POST, etc.) to service layer functions.
  - Handles request parsing and validation using `domain_models/requests.py` models.
  - Serializes successful responses using `domain_models/responses.py` models.
  - Catches domain-specific exceptions from the service layer and maps them to appropriate HTTP error responses.
- **Rules:** Contains no business logic. Its role is strictly limited to API routing and presentation.

#### `services.py`
- **Purpose:** Contains the core business logic for the domain.
- **Responsibilities:**
  - Implements the primary operations and workflows.
  - Orchestrates calls to the data access layer (`db.py`) or other services.
  - Raises domain-specific exceptions (`exceptions.py`) when business rules are violated or errors occur.
- **Rules:** Should not contain any direct database access code (e.g., SQL queries) or API-level code (e.g., request/response handling).
- **Note:** Services are currently implemented as functions across most domains (ai_copilot, strategies, indicators). Future Story 3.5 will standardize whether to use function-based or class-based patterns consistently.

#### `db.py`
- **Purpose:** The data access layer for the domain.
- **Responsibilities:**
  - Encapsulates all database interactions (CRUD operations).
  - Maps between database rows and domain entities (`domain_models/entities.py`).
  - Implements the Repository Pattern, often as a class (`<DomainName>DataLayer`).
- **Rules:** Contains only data access logic. It should not contain any business logic. It should raise shared database exceptions from `utils.db_exceptions.py`.

#### `exceptions.py`
- **Purpose:** Defines custom, domain-specific exceptions.
- **Responsibilities:**
  - Provides a set of named exceptions that represent specific error conditions within the domain (e.g., `StrategyNotFoundError`, `InvalidSignalError`).
- **Rules:** Exceptions should be descriptive and inherit from a common base exception if applicable.

#### `domain_models/`
This package contains all data models for the domain, separated by their function. This pattern improves upon the existing `data_models` structure found in the `ai_copilot` domain by explicitly separating concerns.

##### `domain_models/entities.py`
- **Purpose:** Defines the core domain entities.
- **Responsibilities:**
  - Represents the primary objects and concepts of the domain.
  - These models are used internally by the service and data layers and often correspond to database tables.
  - May include validation logic for the entity's state.

##### `domain_models/requests.py`
- **Purpose:** Defines the data transfer objects (DTOs) for incoming API requests.
- **Responsibilities:**
  - Used by `routes.py` and Flask-RESTX for request body validation and deserialization.
- **Rules:** These models represent the public API contract for *input*.

##### `domain_models/responses.py`
- **Purpose:** Defines the DTOs for outgoing API responses.
- **Responsibilities:**
  - Used by `routes.py` and Flask-RESTX for serializing data sent back to the client.
- **Rules:** These models represent the public API contract for *output*.

## Example

For a `strategies` domain, the structure would be:

```
src/MangroveApp/domains/strategies/
├── __init__.py
├── routes.py         # Defines /api/v1/strategies endpoints
├── services.py       # Contains StrategyService class with create_strategy() logic
├── exceptions.py     # Defines StrategyNotFoundError
├── domain_models/
│   ├── __init__.py
│   ├── entities.py   # Defines Strategy entity
│   ├── requests.py   # Defines CreateStrategyRequest model
│   └── responses.py  # Defines StrategyResponse model
└── db.py             # Contains StrategyDataLayer with methods to save/load strategies
```

## Conventions

1.  **Separation of Concerns:** Each module has a single, well-defined responsibility. Do not mix business logic, data access, and API routing.
2.  **Dependency Flow:** Dependencies should flow inwards: `routes` -> `services` -> `db`. A layer should only depend on layers below it or at the same level (e.g., a service can call another service).
3.  **Error Handling:** Services raise specific exceptions. Routes catch these exceptions and translate them into user-friendly HTTP responses. The data layer raises generic database exceptions.
4.  **Modeling:** Use distinct models for API requests/responses and internal domain entities to decouple the public API from the internal implementation.

---

## Shared Infrastructure

Certain components serve MULTIPLE execution contexts and are shared across domains. These are **NOT** part of the standard domain structure:

### Location: `src/MangroveApp/domains/managers/`

**Components:**
- `account_manager.py` - Manages trading account state and operations
- `risk_manager.py` - Handles risk calculations and position limits
- `trade_manager.py` - Manages trade lifecycle and execution

**Purpose:**
- Shared infrastructure for LIVE TRADING and BACKTESTING
- Reusable across multiple domains and execution contexts
- NOT domain-specific

**Usage:**
- Primary use: Live trading execution via API endpoints
- Secondary use: Backtesting simulations via BacktestService
- Services receive managers as injected dependencies
- Initialized once and reused to maintain state consistency

### Location: `src/MangroveApp/domains/managers/trading_system.py`

**Purpose:**
- Orchestrates trading system operations across contexts
- Primary use: Live trading system orchestration
- Secondary use: Backtesting simulations via SimulationRunner

**Dependency Injection:**
- Services that depend on managers or trading_system receive them as constructor dependencies
- Enables code reuse across live and backtesting contexts
- Supports testability through mockable dependencies

**Rule:**
- Never duplicate managers or trading_system functionality in domain-specific code
- Always inject shared infrastructure rather than instantiate multiple instances
- This ensures consistent state and behavior across execution contexts

---

## Conventions
