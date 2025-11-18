# epic: ai copilot agent framework

## executive summary

The AI Copilot domain has scattered, incomplete, and untested components. States exist but are unused. MCP is stubbed but not implemented. Tool execution framework doesn't exist. Context is now available (Story 4.3) but can't be used by the agent. This epic brings all pieces together into a working agent system that can generate and validate trading strategies end-to-end.

**Critical**: This is ONE epic, not separate stories. All stories are deeply interdependent.

---

## problem statement

### Current State (Broken)

```
User Chat Input
    |
    v
[State Machine exists but:]
  - 14 states implemented but never executed
  - No idea if states work or are broken
  - Assume MCP functions exist (they don't)
  - No error handling for missing tools
    |
    v
[MCP Layer:]
  - mcp_client.py exists but is stub
  - tool_spec.json defined but not executable
  - No framework to execute tools
  - No sandbox for code execution
  - No results returned to LLM
    |
    v
[Result: Conversation breaks, strategy never generated]
```

### Why It's Broken

1. **No Ground Truth Audit**
   - README says things are "implemented" 
   - But implementation may be incomplete or wrong
   - No systematic review of actual code state

2. **MCP is Not Real**
   - mcp_client.py calls undefined tools
   - tool_spec.json is just JSON, not executable
   - No framework to receive tool calls from LLM
   - No way to execute and return results

3. **States Are Orphaned**
   - 14 states implemented in `/controller/states/`
   - Never tested individually
   - Never tested in sequence
   - Never integrated into chat flow
   - Assume MCP works (it doesn't)

4. **No Tool Execution**
   - validate_signal() endpoint exists (Story 5.3)
   - But state machine can't call it
   - LLM can't use results
   - No feedback loop

5. **Context Exists But Unused**
   - Story 4.3 implemented context loading
   - But LLM can't USE context to generate code
   - No execution of generated code
   - No validation of generated code

---

## proposed epic structure

### Story 1: Repository Audit & Ground Truth (5 days)

**Objective**: Determine actual current state by reading code, not trusting docs.

**Deliverables**:
1. Complete tree diagram of ai_copilot domain
2. For each key file: current state assessment
   - What's actually implemented
   - What's incomplete/stubbed
   - What's missing
   - What's broken/untested
3. State checklist: Which of 14 states are actually complete
4. MCP assessment: What's real vs stubbed
5. Dependency graph: Which components block which
6. Ground truth document with findings

**Acceptance Criteria**:
- [ ] All 14 state files reviewed
- [ ] mcp_client.py and tool_loader.py fully understood
- [ ] tool_spec.json and agentic/ specs reviewed
- [ ] Current state document created
- [ ] Dependency diagram created
- [ ] No assumptions, only code facts

**Why First**: Without ground truth, all other stories are guesses.

---

### Story 2: MCP Tool Execution Framework (7 days)

**Objective**: Build the missing framework for LLM to call tools and get results back.

**Problem**: 
- LLM generates tool calls
- No code to receive and execute them
- No way to return results to LLM

**Deliverables**:
1. Tool execution interface
   - Receive tool call from LLM (function name + params)
   - Route to correct implementation
   - Execute with error handling
   - Return result in LLM-consumable format

2. Implement core MCP tools:
   - get_reference_context(context_id) - returns context files
   - validate_json_strategy(strategy) - validates strategy JSON
   - lint_and_import_python(code) - checks Python syntax
   - signal_validation(code, test_data) - calls Story 5.3 endpoints
   - run_backtest(strategy) - calls backtesting service
   - write_artifacts(files) - saves generated files

3. Tool registry/dispatcher
   - Map tool_spec.json to implementations
   - Error handling for missing tools
   - Logging and monitoring

4. Tests
   - Each tool tested in isolation
   - Tool calls mocked from LLM
   - Results verified
   - Error cases handled

**Acceptance Criteria**:
- [ ] Tool execution framework works
- [ ] All 6 core tools implemented
- [ ] Tools callable from external code
- [ ] Error handling complete
- [ ] 30+ unit tests passing
- [ ] No integration yet (isolated)

---

### Story 3: State Machine Unit Validation (10 days)

**Objective**: Validate each state works in isolation.

**Problem**: 
- 14 states implemented but never tested
- No idea which ones work
- Some may be broken

**Deliverables**:
1. For each of 14 states:
   - Unit test in isolation
   - Mock inputs from previous state
   - Mock MCP client (from Story 2)
   - Verify execute() works
   - Verify output format correct
   - Verify error handling

2. State transition tests
   - Output of State N = Input of State N+1
   - Verify context passes correctly
   - Verify metadata flows

3. Test coverage report
   - Which states work
   - Which states broken/incomplete
   - What needs fixing

**Acceptance Criteria**:
- [ ] All 14 states unit tested
- [ ] 14 states execute without error
- [ ] Output formats verified
- [ ] Transitions validated
- [ ] 40+ state tests passing
- [ ] Broken states identified

---

### Story 4: State Machine Integration (8 days)

**Objective**: Wire state machine into chat flow.

**Problem**:
- States exist and work (from Story 3)
- But not connected to chat
- Chat endpoint doesn't call state machine
- No context passed between chat and states

**Deliverables**:
1. Update chat routes
   - Receive user message
   - Determine current state
   - Call state_machine.execute(state, context, input)
   - Get result and response
   - Store updated context
   - Return to user

2. Context management
   - Store WorkingContext with each chat
   - Retrieve on next message
   - Update after each state

3. State transition logic
   - From state result, determine next state
   - Handle all transitions
   - Handle terminal states

4. Error handling
   - State execution errors
   - MCP tool errors
   - User-facing error messages

5. Integration tests
   - End-to-end: chat message through states
   - Mock LLM responses
   - Verify full cycle works

**Acceptance Criteria**:
- [ ] Chat flow calls state machine
- [ ] Context persisted with chats
- [ ] All 14 states reachable
- [ ] Transitions working
- [ ] Error handling tested
- [ ] 20+ integration tests passing

---

### Story 5: Agent Conversation Loop (6 days)

**Objective**: Create feedback loop where LLM calls tools, gets results, and continues.

**Problem**:
- States call MCP tools
- But LLM response not handled
- Tool results not fed back to LLM
- No loop until strategy complete

**Deliverables**:
1. Agent loop implementation
   - Send state prompt to LLM
   - Receive response with tool calls
   - Execute tools (Story 2)
   - Feed results back to LLM
   - Loop until terminal state

2. Tool call handling
   - Parse LLM tool calls
   - Route to implementations
   - Collect results
   - Format for LLM context

3. Convergence handling
   - Detect when strategy complete
   - Detect errors/loops
   - Max iterations limit
   - Timeout handling

4. Tests
   - Mock LLM with hardcoded responses
   - Verify tool calls work
   - Verify loop completes
   - Verify error cases

**Acceptance Criteria**:
- [ ] Agent loop executes
- [ ] Tool calls handled
- [ ] Results fed to LLM
- [ ] Terminal state detected
- [ ] Loop exits cleanly
- [ ] 15+ loop tests passing

---

### Story 6: End-to-End Testing (5 days)

**Objective**: Full integration test of entire workflow.

**Deliverables**:
1. End-to-end tests
   - Full conversation from start
   - Strategy generated from request
   - All states exercised
   - All tools called
   - Strategy saved

2. Test scenarios
   - Happy path: Simple SMA strategy
   - Edge case: Complex multi-signal strategy
   - Error case: Invalid user input
   - Error case: Backtest fails
   - Recovery: User refines strategy

3. Performance testing
   - Time to complete strategy
   - Token usage per strategy
   - Context size verification

4. Documentation
   - Example conversation flow
   - What LLM sees at each step
   - Tool call examples
   - Error handling examples

**Acceptance Criteria**:
- [ ] Happy path works end-to-end
- [ ] Edge cases handled
- [ ] Error cases recover
- [ ] Performance acceptable
- [ ] Documentation complete
- [ ] 10+ e2e tests passing

---

### Story 7: Signal Bank Integration (5 days)

**Objective**: plan_signals_state checks signal bank before generating.

**Deliverables**:
1. Signal bank search
   - Query existing signals by requirements
   - Match against parameters
   - Return candidates to LLM

2. plan_signals_state update
   - Call signal bank search
   - Present options to LLM
   - LLM chooses reuse or generate
   - Continue workflow

3. Reuse flow
   - If signal chosen from bank
   - Skip generation steps
   - Proceed to validation
   - Use Story 5.3 validation endpoints

4. Tests
   - Signal bank queries work
   - Reuse path works
   - Generation path still works

**Acceptance Criteria**:
- [ ] Signal bank search works
- [ ] LLM can choose existing signals
- [ ] Reuse path validated
- [ ] 8+ tests passing

---

## dependencies & sequencing

```
Story 1 (Audit)
    |
    v (findings inform all others)
    |
Story 2 (MCP Tools) --- Story 3 (State Unit Tests)
    |                              |
    |______________________________|
                 |
                 v
            Story 4 (Integration)
                 |
                 v
            Story 5 (Loop)
                 |
                 v
            Story 6 (E2E Tests)
                 |
                 v
            Story 7 (Signal Bank)
```

**Critical Path**: 1 -> 2 -> 4 -> 5 -> 6 -> 7
**Parallel Work**: Stories 2 and 3 can run in parallel (different concerns)

**Total Timeline**: ~46 days
- Story 1: 5 days (blocking all others)
- Stories 2+3: 7+10 = 17 days (parallel)
- Story 4: 8 days (after 2+3)
- Story 5: 6 days (after 4)
- Story 6: 5 days (after 5)
- Story 7: 5 days (after 6)

---

## success criteria (epic-level)

- [ ] Ground truth audit complete
- [ ] MCP tool framework working
- [ ] All 14 states unit tested and working
- [ ] State machine integrated into chat
- [ ] Agent conversation loop functional
- [ ] End-to-end strategy generation works
- [ ] Signal bank integration complete
- [ ] 100+ tests passing
- [ ] No "implemented but unused" code
- [ ] Full integration tested

---

## acceptance gates

**Before Story 2**: Story 1 complete, ground truth documented
**Before Story 4**: Stories 2 and 3 complete, all tools and states validated
**Before Story 5**: Story 4 complete, chat flow integrated
**Before Story 6**: Story 5 complete, agent loop working
**Before Story 7**: Story 6 complete, full workflow stable

---

## key risks

1. **Incomplete State Implementations** (from audit)
   - Mitigation: Story 1 identifies, Story 3 validates

2. **MCP Tool Complexity** (Story 2)
   - Mitigation: Start with simple tools, build up

3. **State Transition Failures** (Story 4)
   - Mitigation: Story 3 validation prevents most issues

4. **Agent Loop Infinite Loops** (Story 5)
   - Mitigation: Max iteration limit, timeout

5. **Token Usage Explosion** (Story 5+)
   - Mitigation: Context pruning, careful prompting

---

## notes

- This is ONE coherent epic, not separate stories
- Each story depends on previous ground truth
- No story is "optional" or "nice to have"
- All must be completed for working agent
- Incremental approach enables testing at each step
- Each story adds value independently


# MCP Function Mapping by State

## Overview
This document maps each state to the MCP functions it will call from `agentic/tool_spec.json`.

## MCP Functions Available

From `agentic/tool_spec.json`:
1. `get_reference_context` - Return authoritative reference context text
2. `validate_json_strategy` - Validate JSON config against schema
3. `lint_and_import_python` - Static check + import test for Python
4. `signal_validation` - Run minimal test to confirm signals work
5. `write_artifacts` - Persist strategy artifacts at given stage

## State → MCP Function Mapping

### collect_user_input
- **MCP Functions**: 
  - `get_reference_context(context_id)`
- **Purpose**: Get available indicators/functions to ask informed questions
- **Input**: context_id (e.g., "strategy_templates")
- **Output**: Reference text with available indicators

### plan_signals
- **MCP Functions**: None
- **Reason**: Pure analysis of strategy request to derive rule names

### generate_signal
- **MCP Functions**: 
  - `get_reference_context(context_id)`
- **Purpose**: Get signal templates and examples for code generation
- **Input**: context_id (e.g., "signal_templates")
- **Output**: Reference text with signal function templates

### validate_signal
- **MCP Functions**: 
  - `validate_json_strategy(strategy_json)`
  - `lint_and_import_python(python_code)`
- **Purpose**: 
  - Validate strategy JSON against schema
  - Check Python syntax and imports
- **Input**: 
  - strategy_json: Generated strategy configuration
  - python_code: Generated Python function
- **Output**: 
  - Validation results with errors if any

### signal_validation
- **MCP Functions**: 
  - `signal_validation(python_code, strategy_json, asset, timeframe, lookback_bars)`
- **Purpose**: Run minimal test with real data to verify signals work
- **Input**: 
  - python_code: Generated Python function
  - strategy_json: Strategy configuration
  - asset: Asset symbol (e.g., "BTC")
  - timeframe: Timeframe (e.g., "1HR")
  - lookback_bars: Number of bars to test (50-200)
- **Output**: 
  - ran: boolean (whether test completed)
  - trades: integer (number of trades generated)
  - errors: array of error messages

### repair
- **MCP Functions**: 
  - `get_reference_context(context_id)`
- **Purpose**: Get examples and templates to fix validation failures
- **Input**: context_id (e.g., "error_fixes")
- **Output**: Reference text with repair examples

### assemble_package
- **MCP Functions**: 
  - `write_artifacts(stage, filename, contents, filetype)`
- **Purpose**: Persist temporary artifacts before backtest
- **Input**: 
  - stage: "temp"
  - filename: Rule name
  - contents: Python code
  - filetype: "py"
- **Output**: 
  - ok: boolean
  - path: string (file path)

### request_backtest
- **MCP Functions**: None
- **Reason**: Pure payload preparation for backend

### backtest_results
- **MCP Functions**: None
- **Reason**: Pure threshold evaluation of received metrics

### request_display_name
- **MCP Functions**: None
- **Reason**: Pure prompt generation

### persist
- **MCP Functions**: 
  - `write_artifacts(stage, filename, contents, filetype)`
- **Purpose**: Save final Python and JSON files
- **Input**: 
  - stage: "final"
  - filename: Strategy name with timestamp
  - contents: Python code or JSON config
  - filetype: "py" or "json"
- **Output**: 
  - ok: boolean
  - path: string (file path)

### done
- **MCP Functions**: None
- **Reason**: Terminal state, no external calls needed

## Implementation Notes

### MCP Client Integration
Each state will receive an MCP client instance to call these functions:

```python
class BaseState:
    def __init__(self, mcp_client):
        self.mcp_client = mcp_client
    
    def call_mcp_function(self, function_name: str, **kwargs):
        return self.mcp_client.call_function(function_name, **kwargs)
```

### Error Handling
- MCP function calls should be wrapped in try/catch
- Failed MCP calls should return error information
- States should handle MCP failures gracefully

### Function Validation
- Input parameters should be validated against `tool_spec.json` schemas
- Output should be validated against expected return types
- Invalid calls should be rejected before sending to MCP server
