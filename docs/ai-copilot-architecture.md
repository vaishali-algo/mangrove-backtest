# AI Copilot Domain Architecture

## Directory Tree Structure

```
ai_copilot/
├── __init__.py                          # Domain initialization
├── routes.py                            # Flask-RESTX endpoints (chat, conversations)
├── services.py                          # Service layer (conversation mgmt, OpenAI orchestration)
├── db.py                                # Data layer (ChatDataLayer, Chat/Conversation entities)
├── exceptions.py                        # Domain-specific exceptions
├── README.md                            # Domain overview
│
├── controller/                          # STATE MACHINE & WORKFLOW ORCHESTRATION
│   ├── __init__.py
│   ├── README.md                        # State machine documentation
│   ├── development_plan.md              # Implementation phases
│   ├── mcp_function_mapping.md          # MCP function mapping
│   ├── state_machine.py                 # StateMachine coordinator (orchestrates workflow)
│   │
│   └── states/                          # 14 state implementations
│       ├── __init__.py
│       ├── base_state.py                # BaseState abstract class
│       ├── collect_user_input_state.py  # Get user input
│       ├── clarify_state.py             # Generate clarification questions
│       ├── clarify_or_plan_state.py     # Route: ask more or plan?
│       ├── plan_signals_state.py        # Derive required signal names
│       ├── generate_signal_state.py     # Create signal code + metadata
│       ├── validate_signal_state.py     # Static validation (syntax, schema)
│       ├── signal_validation_state.py   # Runtime validation (execution, trades)
│       ├── repair_state.py              # Fix validation failures
│       ├── assemble_package_state.py    # Import/register all signals
│       ├── request_backtest_state.py    # Prepare backtest request
│       ├── backtest_results_state.py    # Evaluate backtest metrics
│       ├── request_display_name_state.py# Ask for strategy name
│       ├── persist_state.py             # Save final strategy files
│       └── done_state.py                # Terminal success state
│
├── mcp/                                 # MODEL CONTEXT PROTOCOL (LLM Tool Integration)
│   ├── __init__.py
│   ├── mcp_client.py                    # MCP client for LLM tool calls
│   └── tool_loader.py                   # Load MCP tools/functions
│
├── agentic/                             # WORKFLOW SPECIFICATIONS (JSON)
│   ├── signal_spec.json                 # Signal generation contract/template
│   ├── strategy_validation_spec.json    # Strategy validation rules
│   ├── threshold_spec.json              # Threshold configuration
│   └── tool_spec.json                   # Tool definitions for MCP
│
├── context/                             # STRATEGY CONTEXT & SCHEMA
│   ├── strategy_schema.json             # Strategy metadata schema
│   └── example_bundle.txt               # Example context for LLM
│
├── prompts/                             # PROMPT TEMPLATES & WORKFLOW
│   ├── __init__.py
│   ├── strategy_creation_workflow.json  # Main workflow definition
│   │
│   └── old/                             # Legacy prompts (unused)
│       ├── chatgpt.py
│       ├── copilot_prompt.md
│       ├── llm.py
│       ├── prompts.py
│       ├── q_agent.py
│       └── q_prompt.yaml
│
├── domain_models/                       # DATA MODELS
│   ├── __init__.py
│   ├── conversation_models.py           # Chat/Conversation data models
│   └── state_machine_models.py          # WorkingContext, StateResult models
│
└── utils/                               # UTILITY FUNCTIONS
    └── __init__.py
```

---

## Organizational Breakdown

### 1. **Core API Layer** (`routes.py`, `services.py`, `db.py`)
- **Purpose**: REST endpoints for chat conversations
- **Status**: ✅ WORKING
- **API Endpoints**:
  - `POST /api/v1/ai-copilot/start_new_conversation` - Create chat
  - `GET /api/v1/ai-copilot/list_conversations` - List chats
  - `POST /api/v1/ai-copilot/chat/{session_id}` - Send message
  - `GET /api/v1/ai-copilot/conversations/{session_id}/history` - Get history
  - `POST /api/v1/ai-copilot/save_strategy` - BROKEN (needs Epic 4 integration)

**Issue**: `save_strategy` endpoint returns 500 because it doesn't use the state machine yet.

---

### 2. **State Machine Controller** (`controller/`) - NEEDS REVIEW / INCOMPLETE
- **Purpose**: Orchestrate the multi-step strategy creation workflow
- **Status**: CODE EXISTS but NOT INTEGRATED INTO CHAT FLOW - REQUIRES IMPLEMENTATION
- **14 States**:
  1. `collect_user_input` - Get initial strategy request
  2. `clarify_or_plan` - Route decision
  3. `clarify` - Generate clarification questions
  4. `plan_signals` - Derive required signal names
  5. `generate_signal` - Create signal code + metadata
  6. `validate_signal` - Static validation (syntax, schema)
  7. `signal_validation` - Runtime validation (execution, trades)
  8. `repair` - Fix violations
  9. `assemble_package` - Register signals
  10. `request_backtest` - Prepare backtest
  11. `backtest_results` - Evaluate results
  12. `request_display_name` - Ask for name
  13. `persist` - Save files
  14. `done` - Terminal state

**Problem**: State machine exists but is NOT wired into the chat flow. `save_strategy` endpoint doesn't call it.

---

### 3. **MCP (Model Context Protocol)** (`mcp/`) - NEEDS REVIEW / INCOMPLETE
- **Purpose**: Tool integration for LLM function calls
- **Status**: CODE EXISTS but PARTIALLY IMPLEMENTED - REQUIRES REVIEW AND COMPLETION
- **Components**:
  - `mcp_client.py` - Client for calling MCP tools (incomplete)
  - `tool_loader.py` - Load tool definitions (incomplete)
- **Integration**: Not yet integrated with state machine - BLOCKED by context implementation

---

### 4. **Specifications & Schemas** (`agentic/`, `context/`, `prompts/`)
- **Purpose**: Define contracts and templates for AI generation
- **Status**: ✅ COMPLETE
- **Key Files**:
  - `signal_spec.json` - Strict signal generation contract
  - `strategy_schema.json` - Strategy metadata structure
  - `strategy_creation_workflow.json` - Workflow state transitions
  - `tool_spec.json` - Tool definitions

**These define WHAT signals should look like and HOW they should be generated.**

---

### 5. **Data Models** (`domain_models/`)
- **Purpose**: Python models for workflow state and data
- **Status**: ✅ COMPLETE
- **Models**:
  - `Chat`, `Conversation` - Conversation entities
  - `WorkingContext` - Workflow state holder
  - `StateResult` - State execution result

---

## Current Problem: The Missing Link

```
Today's Flow:
┌──────────────────┐
│ POST /chat       │
│ send message     │
└────────┬─────────┘
         │
         v
┌──────────────────┐
│ services.py      │
│ calls OpenAI API │
└────────┬─────────┘
         │
         v
┌──────────────────┐
│ returns response │
│ to user          │
└──────────────────┘

X What's MISSING:
  - State machine is not called
  - Workflow context not tracked
  - Signal generation not orchestrated
  - No multi-turn strategy creation flow
  - save_strategy returns 500 (not implemented)
```

---

## Critical Prerequisite: Story 4.3 Context Implementation

**BEFORE ANY INTEGRATION WORK, Story 4.3 MUST be done first (separate from signal validation):**
- Story 4.3: Implement Context Persistence - PREREQUISITE
  - Store WorkingContext with chat records
  - Enable multi-turn state tracking
  - Persist across chat messages
  - BLOCKS all downstream stories (4.4, 4.5, 4.6)

**This is NOT the signal validation (that is Story 5.3 - COMPLETE).**
**This is AI Copilot context management - SEPARATE requirement.**

---

## Story Ordering in Epic 4

Current tasks in Epic 4:
- 4.1: Merge MCP and Controller Components - REQUIRES REVIEW
- 4.2: Wire State Machine into Chat Flow - DEPENDS ON 4.1 + CONTEXT
- 4.3: Implement Context Persistence - PREREQUISITE (DO FIRST)
- 4.4: Integrate Context and Strategy Schema - DEPENDS ON 4.3
- 4.5: Integrate Prompts and Agentic Workflow - DEPENDS ON 4.3, 4.4
- 4.6: Refactor save_strategy Endpoint - DEPENDS ON 4.2
- 4.7: Add State Machine Logging and Error Handling - POLISH

---

## Story 5.3: Signal Validation Workflow - COMPLETE

**Status: DONE**
- 6 validation functions fully implemented
- 5 validation API endpoints
- 36 unit tests passing
- 284 total tests passing (100%)
- Complete documentation with 50+ examples
- Auto-validation on signal creation

Provides validation layer for signal generation.

---

## Story 5.4: Integrate Signal Bank with AI Copilot

**Status: NOT STARTED**

This is about making the signal generation states USE the signal bank:

Currently:
- `generate_signal_state` creates signals from scratch
- No integration with signal bank search/reuse

Future (5.4):
- `plan_signals_state` checks signal bank first
- Reuse existing signals if they match requirements
- Only generate new signals if not found
- Auto-validate signals using Story 5.3 validation endpoints

---

## Critical Insight: The Dependency Chain

Context Implementation is PREREQUISITE:
4.3 (Context) must be done FIRST - DO NOT SKIP
  - Store WorkingContext with chats
  - Enable multi-turn workflow
  - Blocks all downstream work

Story 5.3 (Signal Validation) provides: DONE
  - 5 validation API endpoints
  - 6 validation functions
  - Auto-validation on creation

Story 4.4 (Context/Schema) uses 4.3 CONTEXT:
  - State machine integration with context
  - Signal generation orchestration
  - Workflow persistence

Story 5.4 (Signal Bank Integration) uses 5.3 + 4.3:
  - Check signal bank for existing signals
  - Generate new signals with 5.3 validation
  - Store validated signals with 4.3 context

---

## Recommended Approach: Rethink 4.4 vs 5.4

### REQUIRED: Do Story 4.3 Context Implementation FIRST

Story 4.3: Implement Context Persistence is PREREQUISITE
- Must be done before any state machine integration
- Enables multi-turn workflow tracking
- Required by ALL downstream stories (4.4, 4.5, 4.6, 5.4)
- Timeline: ~5-7 days

---

### After 4.3, Two Path Options:

### Path A: Complete Epic 4 Full Polish
1. 4.1: Merge MCP and Controller (3-4 days)
2. 4.2: Wire State Machine into Chat (3-4 days)
3. 4.4: Integrate Context and Strategy Schema (3-4 days)
4. 4.5: Integrate Prompts and Agentic Workflow (3-4 days)
5. 4.6: Refactor save_strategy Endpoint (2-3 days)
6. 4.7: Add Logging and Error Handling (2-3 days)

Result: Fully polished, persistent, complete workflow
Timeline: ~20-25 days after 4.3

Then: Do 5.4 (Signal Bank Integration)
- Add signal bank search and reuse logic
- Integrate with 5.3 validation endpoints
- Timeline: ~5 days

---

### Path B: Fast Value Delivery
1. 4.1: Merge MCP and Controller (3-4 days)
2. 4.2: Wire State Machine into Chat (3-4 days)
3. 5.4: Signal Bank Integration (5 days)
   - Add signal bank search to plan_signals
   - Reuse existing signals when found
   - Call Story 5.3 validation endpoints
   - REQUIRES 4.3 context completed

Result after ~17-20 days total (4.3 + 4.1 + 4.2 + 5.4):
- Chat works with state machine
- Signal bank is consulted and reused
- Signals auto-validated with 5.3 endpoints
- Users can generate OR reuse signals

Remaining (4.4, 4.5, 4.6, 4.7) can be done incrementally

---

## Key Point: Story 4.3 Context is Non-Negotiable

CONTEXT IMPLEMENTATION (4.3) must happen first:
- Enables state tracking across turns
- Required by state machine integration
- Foundation for all workflow persistence
- Timeline: ~5-7 days (dedicated work)

---

## Architecture Diagram: Post-Integration

POST /chat - User sends message
  |
  v
routes.py (endpoint)
  |
  v
State Machine (controller/) - needs 4.3 context
  |
  |- 1. collect_user_input
  |- 2. clarify_or_plan
  |- 3. clarify
  |- 4. plan_signals  ---> (5.4: Check Signal Bank First)
  |- 5. generate_signal  ---> (LLM via MCP)
  |- 6. validate_signal
  |- 7. signal_validation  ---> (Story 5.3: Validation endpoints)
  |- 8. repair
  |- ... etc ...
  |
  v
Update WorkingContext
  |
  (4.3: Context Persistence - stored in db)
  |
  v
Continue workflow...

PREREQUISITE: Story 4.3 context implementation must enable:
  - Storing WorkingContext with chat records
  - Multi-turn state tracking
  - Context retrieval across chat messages

---

## Summary Table

| Component | Status | Needed For 4.1 | Needed For 4.2 | Needed For 5.4 | Needed For 4.4-4.7 |
|-----------|--------|---|---|---|---|
| Context persistence (4.3) | NOT DONE | NO | YES | YES | YES |
| State machine code | Exists | YES | YES | YES | YES |
| MCP integration | Partial | YES | YES | YES | YES |
| Validation endpoints | DONE (5.3) | NO | NO | YES | NO |
| Signal bank search | NOT DONE | NO | NO | YES | NO |
| Schema validation | NOT DONE | NO | NO | NO | YES |

---

## Story 4.3 Context Implementation Requirements

This is the BLOCKING prerequisite. Must include:

1. Update domain_models/state_machine_models.py:
   - Extend WorkingContext to support persistence

2. Update db.py:
   - Create ContextDataLayer with CRUD operations
   - Add context storage to Conversation entity
   - Store/retrieve WorkingContext by conversation ID

3. Update routes.py:
   - Retrieve stored context on chat message
   - Pass context to state machine

4. Update services.py:
   - Save context after each state execution
   - Enable multi-turn workflow

5. Database schema update:
   - Add context_state column to conversations table
   - JSON storage of WorkingContext

---

## Files That Need Changes for Each Story

### Story 4.3 (PREREQUISITE - Do First)
- `domain_models/state_machine_models.py` - Add persistence support
- `db.py` - Add ContextDataLayer and schema
- `routes.py` - Retrieve/pass context
- `services.py` - Save context after states
- `scripts/mangrove_schema.sql` - Update conversations table

### Story 4.1 (After 4.3)
- `controller/state_machine.py` - Review and cleanup
- `mcp/mcp_client.py` - Review and complete
- `mcp/tool_loader.py` - Review and complete

### Story 4.2 (After 4.1 + 4.3)
- `routes.py` - Wire state machine into chat flow
- `services.py` - Use StateMachine class
- `controller/state_machine.py` - Integration point

### Story 5.4 (After 4.2 + 4.3)
- `controller/states/plan_signals_state.py` - Add signal bank search
- `controller/states/generate_signal_state.py` - Call validation endpoints
- New: Signal bank lookup and reuse logic

### Stories 4.4-4.7 (After 4.3)
- `domain_models/state_machine_models.py` - Add schema validation
- `controller/state_machine.py` - Add error handling
- `routes.py`, `services.py` - Add logging and monitoring

