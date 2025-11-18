# State Machine Controller Documentation

## Overview

The state machine coordinates the strategy creation workflow through discrete states. Each state:
- Takes input data
- Performs specific processing using MCP functions
- Returns structured output with context updates
- The state machine manages context and transitions

## Architecture

### Base State Interface
```python
class BaseState:
    def execute(self, input_data: Dict) -> StateResult:
        """Process input and return result with context updates"""
        pass
```

### State Machine Coordinator
```python
class StateMachine:
    def execute_state(self, state_name: str, context: WorkingContext, input_data: Dict) -> StateResult:
        """Execute a state and handle transitions"""
        pass
```

## State Flow

1. **collect_user_input** → Get initial strategy request or clarification answers
4. **plan_signals** → Derive required rule names
5. **generate_signal** → Create Python code + META for one rule
6. **validate_signal** → Static validation (syntax, imports, schema)
7. **signal_validation** → Runtime validation (actual execution, trades)
8. **repair** → Fix validation failures
9. **assemble_package** → Import all rules into registry
10. **request_backtest** → Prepare backtest request
11. **backtest_results** → Evaluate backtest metrics
12. **request_display_name** → Ask for strategy name
13. **persist** → Save final files
14. **done** → Terminal state

## State Details

### collect_user_input
- **Purpose**: Collect user responses to questions or requests; resolve ambiguities about rules, params, required columns, logic, and data scope
- **MCP Functions**: 
  - `get_reference_context` - Get available indicators/functions
- **Output**: Up to 5 clarification questions and / or the details of the strategy.

### plan_signals
- **Purpose**: Derive the complete set of unique indicator rule names required by the strategy
- **MCP Functions**: None (pure analysis of strategy request)
- **Output**: List of required rule names

### generate_signal
- **Purpose**: Produce exactly one function + META per rule using signal_spec.json
- **MCP Functions**: 
  - `get_reference_context` - Get signal templates and examples
- **Output**: Python code block + META JSON block

### validate_signal
- **Purpose**: Backend preflight checks for the generated function
- **MCP Functions**: 
  - `validate_json_strategy` - Validate strategy JSON schema
  - `lint_and_import_python` - Static check + import test
- **Output**: OK/FAIL + violations list

### signal_validation
- **Purpose**: Short-run execution to verify signals run without errors and can produce at least one trade
- **MCP Functions**: 
  - `signal_validation` - Run minimal test with real data
- **Output**: ran=true, trades>=1, errors

### repair
- **Purpose**: Fix only the reported violations and re-emit the function + META
- **MCP Functions**: 
  - `get_reference_context` - Get examples for fixing violations
- **Output**: Fixed Python code + META

### assemble_package
- **Purpose**: After all rules are valid, assemble/import them so they're registered in RuleRegistry
- **MCP Functions**: 
  - `write_artifacts` - Persist temporary artifacts
- **Output**: Ready status

### request_backtest
- **Purpose**: Prepare a structured backtest request for the backend
- **MCP Functions**: None (pure payload preparation)
- **Output**: Backtest request payload

### backtest_results
- **Purpose**: Receive backend metrics and decide pass/fail
- **MCP Functions**: None (pure threshold evaluation)
- **Output**: PASS/FAIL decision + metrics

### request_display_name
- **Purpose**: Ask the user for a human-friendly strategy display name only after PASS
- **MCP Functions**: None (pure prompt generation)
- **Output**: Display name prompt

### persist
- **Purpose**: Persist functions and strategy config after user provides display name
- **MCP Functions**: 
  - `write_artifacts` - Save final Python and JSON files
- **Output**: File paths + success status

### done
- **Purpose**: Terminal success state
- **MCP Functions**: None
- **Output**: Success status
