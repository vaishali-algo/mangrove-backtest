# Mangrove App

![Tests](https://github.com/MangroveTechnologies/MangroveApp/actions/workflows/tests.yaml/badge.svg)

## Overview

Mangrove App is a strategy development and backtesting service that operates as a black box within a larger trading platform application. This service focuses exclusively on:

- **Strategy Creation**: AI-assisted strategy development through the AI Copilot
- **Strategy Backtesting**: Historical testing of trading strategies with comprehensive metrics

The service does NOT handle:
- Position management
- Order execution
- Wallet/account management
- Live trading operations

These are handled by the parent application that integrates this service. Users interact with this service to create strategies and backtest them; the resulting strategies can then be used by the parent application for actual trading.

Large parts of the product roadmap (AI Copilot agentic workflow, signal library management) are still in development. This README reflects the current capabilities of the backend and how to work with it today.

## Current Capabilities

- **RESTX API** served from `http://localhost:5001` with interactive docs at `/api/v1/docs/`.
- **AI Copilot endpoints** to start/list conversations, send chat messages, and retrieve history. The configuration endpoint now reports artefact filenames from `src/MangroveApp/domains/ai_copilot/{agentic,context,prompts}`.
- **PostgreSQL schema** created by `scripts/mangrove_schema.sql`, including `organization`, `user_tb`, `strategy`, and `chats` tables with seeded default tenant data and a `working_context` JSONB column.
- **Docker workflow** that builds the API image, launches Postgres 15, and runs schema seeding automatically.
- **CI/CD integration** with GitHub Actions that runs automated tests on every push and pull request.
- **OpenAI credential handling** that tries Google Secret Manager first and falls back to `OPENAI_API_KEY` / `OPENAI_KEY` when ADC credentials are unavailable inside Docker.

> NOTE: `/api/ai-copilot/save_strategy` still uses the legacy implementation and is expected to return `500` until it is refactored (Epic 4, Story 4.6).

## Architecture Snapshot

```
app.py                        # Entrypoint (Flask app factory is in src/MangroveApp/__init__.py)
src/MangroveApp/
  |- __init__.py              # Creates Flask app and registers RESTX namespaces
  |- domains/
  |   |- ai_copilot/          # AI Copilot routes, services, controller, prompts, data models
  |   |                        # NOTE: agentic/context/prompts/mcp/controller not yet integrated
  |   |- backtesting/         # Backtesting domain for historical strategy testing
  |   |- strategies/          # Strategy management domain (file-based storage)
  |   \- indicators/          # Signal/indicator library (needs signal bank implementation)
  \- utils/                   # Shared utilities (logging, db helpers, etc.)
scripts/
  \- mangrove_schema.sql      # Schema + seed data executed by Docker Postgres
examples/                     # Sample scripts and generated strategy artefacts
docs/                         # Project documentation (API guide, roadmap, deployment plan, ...)
```

## Service Boundaries

This service operates independently and communicates with a parent application:

- **What We Provide**: Strategy creation tools, backtesting capabilities, signal/indicator library
- **What We Don't Handle**: Positions, orders, wallets, account management (handled by parent app)
- **Integration Points**: Strategy definitions (JSON + Python files) that can be consumed by the parent application

Note: The relationship with the parent application regarding shared references (users, orgs, strategies) is still being determined. This may involve shared databases, separate copies, or API-based integration.

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/delta-labs-ai/MangroveApp.git
cd MangroveApp
```

### 2. Configure environment variables

```bash
cp environment-copy.txt .env
```

Edit `.env` and provide values for:

```
DB_HOST=postgres          # use postgres inside docker, localhost if running services locally
DB_PORT=5432
DB_NAME=mangrove_db
DB_USER=postgres
DB_PASSWORD=postgres

OPENAI_API_KEY=sk-...
OPENAI_ASSISTANT_ID=asst_...
USER_STRATEGIES_DIRECTORY=examples/strategies
```

If you rely on Google Secret Manager, ensure `GCP_PROJECT` and related secret names are set. Inside Docker, missing ADC credentials will fall back to the env vars above.

**Logging Configuration:**
- `LOGGING_LEVEL`: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL). If not set, defaults based on ENVIRONMENT: DEBUG (dev), INFO (production), WARNING (test)
- `ENVIRONMENT`: Environment name (dev, production, test). Affects default log level and console format
- `LOG_TO_FILE`: Enable file logging (true/false). Default: false
- `LOG_FILE_PATH`: Path to log file. Default: logs/app.log
- `LOG_ROTATION_SIZE_MB`: Max file size in MB before rotation. Default: 100
- `LOG_ROTATION_BACKUP_COUNT`: Number of backup files to keep. Default: 5
- `LOG_ROTATION_WHEN`: Time-based rotation (midnight, D, H). Default: None (size-based only)
- `LOG_TO_CLOUD`: Enable cloud logging (placeholder for future). Default: false

The application uses structured JSON logging with correlation IDs for request tracking. Logs include service name, environment, request metadata, and correlation IDs for traceability. In development, console output uses human-readable format for easier debugging.

### 3. Run via Docker (recommended)

```bash
docker compose up -d --build
```

- Postgres initialises using `scripts/mangrove_schema.sql` on first boot.
- The Flask app becomes reachable at `http://localhost:5001` once Postgres reports healthy.
- Swagger / RESTX docs live at `http://localhost:5001/api/docs/`.

Helpful commands:

```bash
docker compose logs -f mangrove-app
# open a psql shell inside the Postgres container
docker compose exec postgres psql -U postgres -d mangrove_db
# stop services and remove volumes (re-seeds schema next run)
docker compose down -v
```

### 4. Run locally (optional)

If you prefer running without containers:

```bash
pip install -e .[dev]
cp environment-copy.txt .env      # override DB_HOST=localhost for local Postgres
python app.py
```

Ensure a local Postgres instance is available with the same schema (run `scripts/mangrove_schema.sql`).

## AI Copilot API Quickstart

Base path: `http://localhost:5001${API_BASE_ROUTE}ai-copilot` (where `API_BASE_ROUTE` defaults to `/api/v1/`)

```bash
# Set API base route (or use default from .env)
API_BASE_ROUTE=${API_BASE_ROUTE:-/api/v1/}
API_PREFIX=${API_BASE_ROUTE%/}  # Remove trailing slash

# 1. Inspect artefact files
curl -s http://localhost:5001${API_PREFIX}/ai-copilot/configuration | jq

# 2. Start a new conversation
SESSION_ID=$(curl -s -X POST http://localhost:5001${API_PREFIX}/ai-copilot/start_new_conversation | jq -r '.conversation.session_id')
echo "Session: $SESSION_ID"

# 3. Send a chat message
curl -s -X POST http://localhost:5001${API_PREFIX}/ai-copilot/chat/$SESSION_ID \
  -H 'Content-Type: application/json' \
  -d '{"message": "Create a simple SMA crossover strategy for BTC/USD on a 1-hour timeframe."}' | jq

# 4. Fetch conversation history
curl -s http://localhost:5001${API_PREFIX}/ai-copilot/conversations/$SESSION_ID/history | jq
```

Refer to `docs/ai-copilot-api-documentation.md` for detailed payloads and additional examples. Note that `${API_PREFIX}/ai-copilot/save_strategy` currently needs to be rewritten before it can be relied upon.

## Indicators API Quickstart

Base path: `http://localhost:5001${API_PREFIX}indicators` (where `API_PREFIX` defaults to `/api/v1/`)

```bash
# List all available signals with metadata
curl -s http://localhost:5001${API_PREFIX}indicators/signals | jq

# Get details for a specific signal
curl -s http://localhost:5001${API_PREFIX}indicators/signals/is_above_sma | jq

# Evaluate a signal against market data
curl -s -X POST http://localhost:5001${API_PREFIX}indicators/signals/is_above_sma/evaluate \
  -H 'Content-Type: application/json' \
  -d '{
    "market_data": [
      {"Close": 100},
      {"Close": 102},
      {"Close": 101},
      {"Close": 103},
      {"Close": 105},
      {"Close": 104}
    ],
    "parameters": {"period": 2}
  }' | jq

# Validate signal parameters
curl -s -X POST http://localhost:5001${API_PREFIX}indicators/signals/is_above_sma/validate-params \
  -H 'Content-Type: application/json' \
  -d '{"parameters": {"period": 20}}' | jq
```

Refer to `docs/indicators-api.md` for complete API documentation with detailed examples for all three built-in signals (is_above_sma, sma_cross_entry, sma_cross_exit).

## Documentation Index

- `docs/ai-copilot-api-documentation.md` - AI Copilot RESTX endpoint reference and curl examples.
- `docs/indicators-api.md` - Indicators API endpoint reference with signal discovery, evaluation, and validation examples.
- `docs/docker.md` - container workflow, troubleshooting, and useful commands.
- `docs/roadmap-epics.md` - roadmap and upcoming technical workstreams.
- `docs/data-layer-pattern.md` - Data layer architecture for AI Copilot domain.
- `docs/test-suite-optimization.md` - Test suite strategy for CI/CD optimization.
- `docs/api-versioning-strategy.md` - API versioning implementation details.
- `docs/error-codes.md` - Standardized error response format and codes.
- `docs/commit-message-format.md` - Conventional Commits guide used by this repo.

## Roadmap Highlights

See `docs/roadmap-epics.md` for the full breakdown. Recent completions and key items on deck:

1. [COMPLETED] Health endpoint for Docker compose checks (Epic 1, Story 1.1)
2. [COMPLETED] Structured logging with JSON format, correlation IDs, and rotation (Epic 1, Story 1.2)
3. [COMPLETED] Standardized error responses and API versioning (Epic 1, Stories 1.3-1.4)
4. [COMPLETED] CI/CD integration with automated tests (Epic 0, Story 0.4)
5. [COMPLETED] Data layer refactoring with repository pattern (Epic 2, All Stories)
6. [COMPLETED] Test suite optimization for fast CI/CD feedback (Epic 0, Story 0.5)
7. Deploy to Google Cloud Run with Cloud SQL (Epic 0, Story 0.6)
8. Refactor `/api/ai-copilot/save_strategy` to align with new file-management flow (Epic 4, Story 4.6)
9. Integrate state machine workflow into chat flow and persist `working_context` (Epic 4)
10. Formalize credential management for non-local environments (Epic 6, Story 6.2)

## Documentation Guide

### Key Documentation Files

- **`docs/ai-copilot-complete.md`** - Complete AI Copilot implementation guide (architecture, state machine, API endpoints, examples, roadmap)
- **`docs/epic-ai-copilot-agent-framework.md`** - High-level epic roadmap and story breakdown
- **`docs/signal-validation-examples.md`** - Signal validation API endpoints with curl examples
- **`docs/backtesting-api-curl-examples.md`** - Backtesting API endpoints with curl examples
- **`docs/indicators-api.md`** - Signal/indicator library API and available signals
- **`docs/commit-message-format.md`** - Commit message standards (Conventional Commits)
- **`docs/commit-message-examples.md`** - Real examples of well-formatted commits
- **`docs/data-layer-pattern.md`** - Data access layer architecture and patterns
- **`docs/domain-structure-standard.md`** - Standard organization of domain-specific code
- **`docs/error-codes.md`** - API error codes and handling
- **`docs/logging-guide.md`** - Structured logging implementation
- **`docs/test-suite-optimization.md`** - Testing framework and optimization strategies

### Development Setup

See "Getting Started" above for initial setup. For detailed development workflows, refer to the appropriate documentation file listed above.

## Contributing

We follow the [Conventional Commits](https://www.conventionalcommits.org/) specification. Format:

```
type(scope): subject
```

Examples:

```
feat(ai-copilot): add configuration artefact listings
fix(docker): ensure compose healthcheck waits for Postgres
docs(readme): update getting started steps
```

Run `npm install` once after cloning; the Husky commit-msg hook will be installed automatically via the `prepare` script. Each commit is checked with commitlint and, if it fails, Git prints a message similar to:

```
Commit message failed Conventional Commits validation.
Use: type(scope): subject
Example: feat(ai-copilot): add new prompt loader
```

Validate commit messages locally:

```bash
echo "feat: demo" | npx commitlint
git log -1 --pretty=format:"%s" | npx commitlint
```

## Support

Questions, issues, or contributions are welcome. Open a GitHub issue or reach out to the core team for assistance. Contributions, feedback, and testing help are appreciated as the platform evolves.

