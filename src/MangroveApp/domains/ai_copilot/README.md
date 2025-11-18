# AI Copilot Domain

## Overview

The AI Copilot domain implements an intelligent conversational agent that helps users create trading strategies through multi-turn dialogue. It uses a **stateless-state-machine pattern** where each HTTP request executes one state, with full state persistence across requests.

## Architecture

### Core Components

1. **StateMachine Orchestrator** (`controller/state_machine.py`)
   - Executes one state per HTTP request
   - Manages `next_mode` promotion for state transitions
   - Comprehensive logging of all transitions

2. **State Implementations** (`controller/states/`)
   - `CollectUserInputState`: Parses initial strategy request
   - `ClarifyState`: Asks for missing information (planned)
   - Additional states for signal planning and generation (planned)

3. **WorkingContext** (`domain_models/state_machine_models.py`)
   - Central state container persisted across requests
   - Fields: `current_mode`, `next_mode`, `strategy_request`, `clarification_answers`, `rules_needed`, `generated_rules`, `metadata`

4. **Data Layer** (`db.py`)
   - Stores chats with `working_context` JSONB field
   - Supports full state persistence and restoration

5. **Service Layer** (`services.py`)
   - Orchestrates context restoration and persistence
   - Integrates state machine with HTTP request handling
   - Manages OpenAI thread creation and message history

6. **Context Management** (`context/`, `context_loader.py`)
   - Loads strategy schemas and example signals
   - Provides LLM with reference material
   - Configurable via environment variables

## State Machine Pattern

### Stateless Design

- States don't maintain internal memory between requests
- All state persisted in `WorkingContext` → database
- Each state is a pure function: `WorkingContext → WorkingContext`

### State Transitions

**Two-Field System:**
- `current_mode`: Currently executing state
- `next_mode`: Next state to execute (empty if no transition)

**Logic:**
```
If next_mode is set:
  1. Promote: current_mode = next_mode
  2. Clear: next_mode = ""
  3. Execute current_mode

Else:
  Execute current_mode
```

### Database Persistence

All state saved to `chats` table as JSONB:
```json
{
  "current_mode": "clarify",
  "next_mode": "plan_signals",
  "strategy_request": { ... },
  "clarification_answers": { ... },
  "rules_needed": [ ... ],
  "generated_rules": { ... }
}
```

## State 1: collect_user_input

### Purpose
Parse initial user input to extract strategy parameters.

### Extracts
- Asset (e.g., "BTC", "ETH", "DOGE")
- Timeframe (e.g., "1H", "15min", "daily")
- Indicators (e.g., "SMA", "RSI")
- Strategy Type (e.g., "momentum", "mean reversion")
- Entry Conditions (e.g., "overbought", "crossover")
- Exit Conditions (e.g., "take profit", "stop loss")

### Decision Logic
- If `asset` AND `timeframe` present → sufficient, transition to `plan_signals`
- Else → insufficient, transition to `clarify`

### Logging
- Function entry/exit with context
- Each extraction step with results
- Decision logic with sufficiency check
- Transition details

## State 2: clarify (Planned)

### Purpose
Request missing information through multi-turn dialogue.

### Behavior
- Identifies missing fields from `strategy_request`
- Asks targeted questions
- Parses clarification responses
- Updates `strategy_request`
- Checks sufficiency again
- Self-transitions until sufficient

### Transitions
```
clarify → plan_signals  (when sufficient)
clarify → clarify       (when still insufficient)
```

## API Endpoints

### Start Conversation
```
POST /api/v1/ai-copilot/start_new_conversation
Response: {
  session_id: UUID,
  openai_thread_id: string,
  created_at: timestamp,
  title: string
}
```

### Send Message (Entry Point to State Machine)
```
POST /api/v1/ai-copilot/chat/{session_id}
Body: { "message": "user input" }

Workflow:
  1. Restore context from database
  2. Execute state machine
  3. Save updated context to database
  4. Add messages to OpenAI thread
  5. Build response based on current_mode

Response: {
  role: "assistant",
  content: "response text",
  state_info: {
    current_mode: string,
    strategy_request: object
  }
}
```

### Get Conversation History
```
GET /api/v1/ai-copilot/conversations/{session_id}/history
Response: {
  history: [
    { role: "user", content: "..." },
    { role: "assistant", content: "..." }
  ]
}
```

### List Conversations
```
GET /api/v1/ai-copilot/conversations
Response: [
  {
    session_id: UUID,
    openai_thread_id: string,
    title: string,
    created_at: timestamp
  }
]
```

## Configuration

### Environment Variables

```bash
# Context files directory
CONTEXT_DIR_PATH=/path/to/context

# Prompts directory
PROMPTS_DIR_PATH=/path/to/prompts

# Agentic tools directory
AGENTIC_DIR_PATH=/path/to/agentic

# OpenAI configuration
OPENAI_API_KEY=sk-...
COPILOT_PROVIDER=openai
```

### Docker Configuration

Context, prompts, and agentic directories are mounted as read-only volumes in `docker-compose.yml`.

## Testing

### Unit Tests
- `tests/unit/test_state1_collect_user_input.py` - 24 tests for State 1
- Coverage: parsing, decision logic, edge cases, error handling

### Test Status
- **Total Tests:** 317
- **Passed:** 317
- **Success Rate:** 100%

### Running Tests
```bash
# Run all tests
docker-compose exec -T mangrove-app pytest tests/ -v

# Run ai_copilot tests only
docker-compose exec -T mangrove-app pytest tests/ -k "ai_copilot" -v

# Run state machine tests
docker-compose exec -T mangrove-app pytest tests/unit/test_state1_collect_user_input.py -v
```

## Logging

### Markers Used
- `[STATE MACHINE]` - Orchestrator events
- `[STATE ENTRY]` - State entry with context
- `[STATE EXIT]` - State exit with results
- `[PROCESSING]` - Processing steps
- `[DECISION]` - Decision logic results
- `[PARSE]` - Parsing operations
- `[ERROR]` - Errors and exceptions

### Example Log Flow
```
[STATE MACHINE] Processing message for session: abc123
[STATE MACHINE] Current mode: collect_user_input
[STATE ENTRY] CollectUserInputState
[PROCESSING] Received user input: I want to trade DOGE on 15min
[PARSE] Asset extraction result: DOGE
[PARSE] Timeframe extraction result: 15min
[DECISION] Sufficient information - scheduling transition to plan_signals
[STATE EXIT] CollectUserInputState
[STATE MACHINE] Working context saved to database
```

## Documentation

- **`docs/state-machine-implementation.md`** - Complete implementation guide and examples
- **`docs/ai-copilot-architecture.md`** - Domain architecture and overview
- **`docs/ai-copilot-chat-api.md`** - Chat API endpoints and curl examples
- **`docs/ai-copilot-audit-ground-truth.md`** - Current state audit and gaps

## Known Gaps

- [ ] State 2 (Clarify) implementation
- [ ] Signal planning state
- [ ] Signal generation state
- [ ] MCP tool execution framework
- [ ] Agentic function calling
- [ ] Strategy persistence

## Next Steps

1. **Implement State 2** - Clarify with self-transitions
2. **Add Integration Tests** - Multi-message workflows
3. **Implement Remaining States** - Complete state machine
4. **Agentic Tools** - MCP tool execution framework
5. **Strategy Storage** - Persist generated strategies

## Key Files

### Core Implementation
- `controller/state_machine.py` - Main orchestrator
- `controller/states/base_state.py` - State base class
- `controller/states/collect_user_input_state.py` - State 1 implementation
- `domain_models/state_machine_models.py` - Data models
- `services.py` - Service layer
- `db.py` - Data layer
- `context_loader.py` - Context file loading

### Configuration
- `context/` - Strategy schemas and examples
- `prompts/` - LLM prompts
- `agentic/` - Tool specifications

### Tests
- `tests/unit/test_state1_collect_user_input.py` - State 1 tests
- `tests/api/test_ai_copilot.py` - Integration tests
