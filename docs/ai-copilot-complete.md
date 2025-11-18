# AI Copilot - Complete Implementation Guide

This document provides a comprehensive overview of the AI Copilot domain architecture, API endpoints, and examples. For detailed state machine implementation details, patterns, logging strategies, and tests, see `docs/state-machine-implementation.md`.

---

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Core Components](#core-components)
4. [Implementation Roadmap](#implementation-roadmap)
5. [API Endpoints & Examples](#api-endpoints--examples)
6. [Testing & Verification](#testing--verification)

---

## Overview

The AI Copilot domain implements an intelligent conversational agent that helps users create trading strategies through multi-turn dialogue. It uses a **stateless-state-machine pattern** where each HTTP request executes exactly one state, with full state persistence across requests via PostgreSQL JSONB.

**Key Features:**
- Multi-turn conversation with context preservation
- State-driven workflow from strategy collection to signal generation
- Comprehensive logging at every transition
- OpenAI integration for thread history
- Extensible state system for new workflow steps

---

## Architecture

### Domain Structure

```
ai_copilot/
├── __init__.py
├── routes.py                    # Flask-RESTX endpoints
├── services.py                  # Service layer and business logic
├── db.py                        # Data layer (Chat CRUD)
├── exceptions.py                # Custom exceptions
├── context_loader.py            # Load context files from disk
├── README.md                    # Domain README
│
├── controller/                  # State machine orchestration
│   ├── state_machine.py         # Executes states, manages transitions
│   └── states/
│       ├── base_state.py        # Abstract state base class
│       ├── collect_user_input_state.py   # State 1: Parse user input
│       ├── plan_signals_state.py         # State 2: Plan required signals
│       └── ... (other states planned)
│
├── mcp/                         # Model Context Protocol (future integration)
│   ├── mcp_client.py            # MCP client for tool calling
│   └── tool_loader.py           # Tool specification loader
│
├── domain_models/
│   ├── state_machine_models.py  # WorkingContext and StateResult dataclasses
│   ├── conversation_models.py   # API request/response models
│   └── entities.py              # Domain entities (Chat)
│
├── agentic/                     # Tool specifications (JSON)
│   ├── tool_spec.json           # MCP tool definitions
│   └── signal_spec.json         # Signal generation contract
│
├── context/                     # Strategy schemas and examples
│   ├── strategy_schema.json     # Strategy structure template
│   ├── example_bundle.txt       # Example strategies and signals
│   └── threshold_spec.json      # Performance thresholds
│
└── prompts/                     # LLM prompts and workflow config
    ├── strategy_creation_workflow.json  # State machine configuration
    └── ... (state-specific prompts)
```

---

## Core Components

### 1. Service Layer (`services.py`)

**Key Function**: `post_message(session_id: str, user_message: str) -> Dict`

**Flow**:
1. Parse session_id as UUID
2. Get or create Chat in database
3. Restore WorkingContext from DB (or initialize if new)
4. Store user message in context metadata
5. Execute StateMachine with context
6. Serialize and persist updated context
7. Add messages to OpenAI thread
8. Build and return API response

### 2. Data Layer (`db.py`)

**Chat Entity**:
```python
class Chat:
    id: UUID
    org_id: UUID
    user_id: UUID
    session_id: UUID
    thread_id: str              # OpenAI thread ID
    working_context: Dict       # Serialized WorkingContext
    created_at: datetime
    updated_at: datetime
```

**ChatDataLayer Methods**:
- `create_chat(org_id, user_id, session_id, thread_id) -> Chat`
- `get_chat_by_session(org_id, user_id, session_id) -> Chat`
- `update_working_context(chat_id, working_context) -> None`

### 3. State Machine (`controller/state_machine.py`)

- Loads and registers all state implementations
- Executes one state per HTTP request
- Manages `next_mode` -> `current_mode` promotion
- Handles logging of all transitions
- Catches and logs errors

**For detailed implementation details, see `docs/state-machine-implementation.md`**

### 4. State Implementations (`controller/states/`)

**Base Class** (`base_state.py`):
```python
class BaseState:
    def __init__(self, logger):
        self.logger = logger
    
    def execute(self, context: WorkingContext) -> WorkingContext:
        """Subclasses implement this method."""
        raise NotImplementedError
```

**State 1: CollectUserInputState** (COMPLETE)
- **Purpose**: Parse user input for strategy parameters
- **Extracts**: asset, timeframe, strategy_type, indicators, entry/exit conditions
- **Decision Logic**:
  - If asset + timeframe + strategy_type present → transition to `plan_signals`
  - Else → self-loop to `collect_user_input` (clarification)
- **Features**:
  - Multi-turn clarification with context merging
  - Conversational responses showing found/missing info
  - 24 comprehensive unit tests (all passing)

**State 2: PlanSignalsState** (STUBBED)
- **Purpose**: Identify required signal functions
- **Extracts**: rules_needed from strategy request
- **Transition**: → `generate_signal`

**Other States** (Planned):
- GenerateSignalState: Use LLM to generate signal code
- ValidateSignalState: Run backend validation checks
- SignalValidationState: Execute signal on test data
- AssemblePackageState: Prepare strategy for backtesting
- RequestBacktestState: Request backtest execution
- BacktestResultsState: Evaluate results

### 5. WorkingContext (`domain_models/state_machine_models.py`)

```python
@dataclass
class WorkingContext:
    session_id: UUID
    user_id: Optional[str] = None
    current_mode: str = "collect_user_input"
    next_mode: str = ""
    strategy_request: Dict = field(default_factory=dict)
    clarification_answers: Dict = field(default_factory=dict)
    rules_needed: List[str] = field(default_factory=list)
    generated_rules: Dict = field(default_factory=dict)
    metadata: Dict = field(default_factory=dict)
```

**Persistence**: Serialized to `chats.working_context` JSONB column in PostgreSQL

### 6. Context Loader (`context_loader.py`)

Loads strategy schemas and examples from disk, using environment variables:
- `CONTEXT_DIR_PATH`: Path to context files (strategy schemas, examples)
- `PROMPTS_DIR_PATH`: Path to prompt files
- `AGENTIC_DIR_PATH`: Path to agentic tool specifications

---

## Implementation Roadmap

### Epic: AI Copilot Agent Framework

**Status**: Stories 1-3 in progress, 4-7 planned

#### Story 1: Repository Audit & Ground Truth (COMPLETE)
- Identified critical gaps
- Established baseline architecture
- Created epic roadmap

#### Story 2: Context Implementation (COMPLETE)
- Environment variable configuration for context, prompts, agentic paths
- Docker volume mounts for all three directories
- ContextLoader for dynamic file loading
- Integration into strategy_creation_workflow.json

#### Story 3: State 1 - Collect User Input (COMPLETE)
- Parse user input for asset, timeframe, strategy_type
- Multi-turn clarification with context merging
- Conversational responses
- Transitions to plan_signals (sufficient) or self-loop (clarifying)
- 24 comprehensive unit tests (all passing)

#### Story 4: State 2 - Plan Signals (PLANNED)
- Analyze strategy request
- Determine required signal functions
- Integrate RAG for signal awareness
- Output: rules_needed list

#### Story 5: State 3 - Generate Signals (PLANNED)
- Use LLM to generate signal code
- Validate against signal_spec.json
- Handle repair loop if validation fails

#### Story 6: MCP Tool Integration (PLANNED)
- Implement tool calling framework
- Execute backend validation functions
- Execute backtesting
- Collect results for next state

#### Story 7: Full Workflow Testing (PLANNED)
- End-to-end conversation flow
- Multi-turn strategy creation
- Result storage
- Performance metrics

---

## API Endpoints & Examples

### Base URL
```
http://localhost:5001/api/v1/ai-copilot
```

### 1. Start New Conversation

**Endpoint**: `POST /start_new_conversation`

**Request**:
```bash
curl -X POST http://localhost:5001/api/v1/ai-copilot/start_new_conversation \
  -H "Content-Type: application/json"
```

**Response**:
```json
{
  "success": true,
  "conversation": {
    "session_id": "550e8400-e29b-41d4-a716-446655440000",
    "openai_thread_id": "thread_abc123",
    "created_at": "2025-11-07T10:00:00.000000",
    "title": "New Conversation",
    "org_id": "00000000-0000-0000-0000-000000000001",
    "user_id": "00000000-0000-0000-0000-000000000002"
  }
}
```

### 2. Send Message (Entry Point to State Machine)

**Endpoint**: `POST /chat/{session_id}`

**Request**:
```bash
SESSION_ID="550e8400-e29b-41d4-a716-446655440000"

curl -X POST http://localhost:5001/api/v1/ai-copilot/chat/$SESSION_ID \
  -H "Content-Type: application/json" \
  -d '{"message": "I want to trade ETH on 4 hour bars with a mean reversion strategy"}'
```

**Response**:
```json
{
  "success": true,
  "response": {
    "role": "assistant",
    "content": "Great! I have all the information I need:\n\n- Asset: ETH\n- Timeframe: 4h\n- Strategy Type: mean_reversion\n\nNow I'll plan the signals needed for your strategy.",
    "state_info": {
      "current_mode": "collect_user_input",
      "strategy_request": {
        "asset": "ETH",
        "timeframe": "4h",
        "strategy_type": "mean_reversion",
        "indicators": [],
        "entry_conditions": [],
        "exit_conditions": []
      }
    }
  }
}
```

### 3. Get Conversation History

**Endpoint**: `GET /conversations/{session_id}/history`

**Request**:
```bash
curl -X GET http://localhost:5001/api/v1/ai-copilot/conversations/$SESSION_ID/history \
  -H "Content-Type: application/json"
```

**Response**:
```json
{
  "success": true,
  "history": [
    {
      "role": "user",
      "content": "I want to trade ETH"
    },
    {
      "role": "assistant",
      "content": "I found:\n  - Asset: ETH\n\nI still need:\n  - Timeframe\n  - Strategy type"
    },
    {
      "role": "user",
      "content": "4 hour bars, mean reversion"
    },
    {
      "role": "assistant",
      "content": "Great! I have all the information..."
    }
  ]
}
```

### 4. List Conversations

**Endpoint**: `GET /list_conversations`

**Request**:
```bash
curl -X GET http://localhost:5001/api/v1/ai-copilot/list_conversations \
  -H "Content-Type: application/json"
```

**Response**:
```json
{
  "success": true,
  "conversations": [
    {
      "session_id": "550e8400-e29b-41d4-a716-446655440000",
      "title": "New Conversation",
      "created_at": "2025-11-07T10:00:00"
    }
  ]
}
```

### 5. Get Configuration

**Endpoint**: `GET /configuration`

**Request**:
```bash
curl -X GET http://localhost:5001/api/v1/ai-copilot/configuration \
  -H "Content-Type: application/json"
```

**Response**:
```json
{
  "success": true,
  "agentic_files": ["tool_spec.json", "signal_spec.json"],
  "context_files": ["strategy_schema.json", "example_bundle.txt"],
  "prompt_files": ["strategy_creation_workflow.json"]
}
```

---

## Testing & Verification

### Unit Tests

Run State 1 tests:
```bash
docker-compose exec -T mangrove-app pytest tests/unit/test_state1_collect_user_input.py -v
```

All tests (317 total):
```bash
docker-compose exec -T mangrove-app pytest tests/ -v
```

### Interactive Testing with curl

**Test Scenario: Multi-turn strategy collection**

```bash
# 1. Start conversation
RESPONSE=$(curl -s -X POST http://localhost:5001/api/v1/ai-copilot/start_new_conversation)
SESSION_ID=$(echo $RESPONSE | jq -r '.conversation.session_id')

# 2. Round 1: Provide asset only
curl -s -X POST http://localhost:5001/api/v1/ai-copilot/chat/$SESSION_ID \
  -H "Content-Type: application/json" \
  -d '{"message": "I want to trade BTC"}' | jq '.response.content'

# 3. Round 2: Add timeframe and strategy
curl -s -X POST http://localhost:5001/api/v1/ai-copilot/chat/$SESSION_ID \
  -H "Content-Type: application/json" \
  -d '{"message": "on 1 hour bars using mean reversion"}' | jq '.response.content'

# 4. Verify context persistence
curl -s -X GET http://localhost:5001/api/v1/ai-copilot/conversations/$SESSION_ID/history | jq '.history'
```

### Database Verification

Check persisted context:
```bash
docker-compose exec -T postgres psql -U postgres mangrove_db -c \
  "SELECT session_id, working_context FROM chats WHERE session_id = '...';"
```

---

## Development Guidelines

### Adding New States

1. **Create state class** in `controller/states/{state_name}_state.py`
2. **Register in StateMachine** (`controller/state_machine.py`)
3. **Add tests** in `tests/unit/test_{state_name}_state.py`
4. **Document** in this file and `docs/state-machine-implementation.md`

### Logging Standards

Use structured logging with markers:
```python
self.logger.info(f"[PARSE] Starting parsing")
self.logger.info(f"[DECISION] Checking sufficiency")
self.logger.info(f"[STATE ENTRY] MyState")
self.logger.info(f"[STATE EXIT] MyState")
```

See `docs/state-machine-implementation.md` for detailed logging strategy and examples.

---

## Related Documentation

- **State Machine Implementation**: `docs/state-machine-implementation.md` - Detailed patterns, logging, tests
- **AI Copilot Epic**: `docs/epic-ai-copilot-agent-framework.md` - High-level roadmap
- **Signal Validation**: `docs/signal-validation-examples.md` - Signal validation API
- **RAG & Signal Bank**: `docs/ai-copilot-rag-and-signal-bank-plan.md` - Context retrieval strategy
- **Data Layer Pattern**: `docs/data-layer-pattern.md` - CRUD operations pattern
