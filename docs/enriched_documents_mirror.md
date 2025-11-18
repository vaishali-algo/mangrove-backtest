# Enriched Vector Database Documents Mirror

This document mirrors exactly what is stored in the `vector_documents` table `content` column.
Each top-level heading is the document name. Use this to verify DB contents and cross-reference queries.

---

# collect_user_input

State: Collect User Input

Purpose: Collect user input, answer questions, or requests for information. Resolve ambiguities about rules, params, required columns, logic, and data scope before generation.

Input Types Accepted:
- initial_strategy_request: User describes desired trading strategy
- clarification_answers: User responds to questions asked by this state
- display_name: User provides human-friendly strategy name

Data Collected:
- objective_type: Strategy category (momentum/mean_reversion/breakout/trend_follow/etc.)
- asset: Trading asset symbol and default asset
- timeframe(s): Trading timeframes using allowed enum
- entry rule(s): Clear boolean conditions that can be implemented in Python
- exit rule(s): Exit conditions or default to TP/SL if not supplied
- risk limits: max_risk_per_trade, daily_loss_limit, max_open_positions (use defaults unless provided)

Validation Triggers (asks more questions if):
- Missing or ambiguous RULE_NAME / rule list
- Missing PARAM_SPEC
- Unclear REQUIRED_COLS
- Unspecified decision logic
- Missing backtest scope: asset, timeframe(s), lookback

Output Format: JSON object with keys: state, input_type, user_response, questions (array)

Max Questions: 5 per interaction

Validation Rules:
- initial_strategy_request: Must describe desired trading strategy
- clarification_answers: Must address questions asked by this state
- display_name: Must be non-empty string, 1-50 characters

Workflow Context:
- Start state: Entry point for state machine
- Next states: Routes to plan_signals when info_sufficient, or loops back for clarification
- Fallback from: backtest_results (if backtest fails)
- Fallback from: request_display_name (returns here to collect display name)

State Machine Routes:
- collect_user_input + info_missing -> collect_user_input (loop)
- collect_user_input + questions_asked -> collect_user_input (loop)
- collect_user_input + info_sufficient -> plan_signals
- collect_user_input + display_name_received -> persist

Related Documents:
- state_machine.json: Overall workflow and state transitions
- plan_signals state: Next state that receives output from this state
- signal_spec.json: Defines what entry/exit rules must conform to
- strategy_schema.json: JSON validation schema for strategy structure

Key Constraints:
- Max 5 questions per loop to avoid user overwhelm
- All required fields must be collected before proceeding
- Cannot proceed to plan_signals with incomplete strategy specification

---

# plan_signals

State: Plan Signals

Purpose: Analyze user strategy request and derive complete set of unique indicator rule names required for both entry and exit conditions. This state bridges user intent to technical signal definitions.

Input: Fully specified user strategy request with entry/exit rules, asset, timeframe(s), and risk parameters
Format: Structured JSON with asset, entry rules, exit rules, risk parameters from collect_user_input

Process:
1. Parse user entry rules and identify required signal names
2. Parse user exit rules and identify required signal names
3. Deduplicate signals across entry and exit
4. Validate each signal name exists in available signal library
5. Return comprehensive list of ALL required signals with parameters

Output: JSON with state=plan_signals, rules_needed array, validation status

Validation:
- Ensures all referenced signal names are available in signals library
- Checks parameter ranges are valid
- Confirms required data columns are available

Workflow Context:
- Previous state: collect_user_input (provides fully specified strategy)
- Next state: generate_signal (consumes rules_needed output)
- Fallback: Returns to collect_user_input if signals undefined or unavailable

Key Constraints:
- All signal names MUST exist in signals_metadata.json
- Parameter values must be within allowed ranges for each signal
- Entry and exit signal lists cannot both be empty
- Minimum 1 signal required for strategy execution

Related Documents:
- collect_user_input state: Provides input strategy specification
- signals_metadata.json: Authoritative signal library with all available signals
- signal_spec.json: Schema and requirements for signal definitions
- generate_signal state: Next state that consumes this output
- state_machine.json: Overall workflow context

Error Handling:
- Signal not found: Clarify with user which signals are available
- Parameter out of range: Adjust or reject invalid parameters
- Missing required data: Ask user for additional data inputs

Integration Points:
- Reads from: signals_metadata.json, user_strategy (from WorkingContext)
- Writes to: WorkingContext.planned_signals
- Feeds into: generate_signal state
- Part of: AI Copilot state machine workflow

---

# generate_signal

State: Generate Signal

Purpose: Produce exactly one function + META per rule using signal_spec.json. Generate executable Python code for each signal in the planned_signals list.

Input: One signal from planned_signals list with name and parameters

Process:
1. Look up signal definition from signals_metadata.json
2. Generate Python function that implements the signal logic
3. Generate META object (metadata) with signal parameters and requirements
4. Validate generated code compiles and has correct structure

Output: JSON with state=generate_signal, signal_name, python_function, meta object

Validation: Generated function must conform to signal_spec.json output_contract and meta_schema

Workflow Context:
- Previous state: plan_signals (provides list of signals to generate)
- Next state: validate_signal (backend preflight checks on generated code)
- Loop: Repeats for each signal in planned_signals list

Uses Documents:
- signal_spec.json: Defines output contract and meta schema that generated code must conform to
- signals_metadata.json: Source definitions and parameters for each signal
- state_machine.json: Workflow context

Key Constraints:
- Must generate exactly one function per signal
- Function must conform to signal_spec.json output_contract
- META must conform to signal_spec.json meta_schema
- Cannot skip or merge multiple signals into one function

Related States:
- plan_signals: Provides the signals to generate
- validate_signal: Checks generated code for correctness
- signal_validation: Runs minimal test on generated code

---

# signal_validation

State: Signal Validation

Purpose: Short-run execution to verify signals run without errors and can produce at least one trade. Tests generated signal code with minimal historical data.

Input: Generated Python code (from generate_signal), strategy JSON, asset, timeframe, lookback_bars

Process:
1. Receives generated signal function and strategy config
2. Runs signal against 50-200 bars of historical data
3. Verifies signal executes without runtime errors
4. Confirms signal produces at least one entry and one exit
5. Returns validation status

Output: JSON with validation result, error messages if any, execution trace

Validation: Signal must produce entries and exits, no runtime errors, completes in reasonable time

Workflow Context:
- Previous state: validate_signal (backend preflight checks)
- Next state: Can branch to next_rule_or_assemble if ok, or repair if fails
- Uses: MCP tool signal_validation (backend testing)

Uses Documents:
- tool_spec.json: Defines signal_validation MCP tool parameters and schema
- strategy_schema.json: Schema for strategy configuration
- threshold_spec.json: Performance thresholds for validation

Key Constraints:
- Test window: 50-200 bars minimum and maximum
- Must produce at least one entry and one exit signal
- Cannot have runtime errors or exceptions
- Execution must complete within timeout

Error Handling:
- Runtime error: Return to repair state for fixes
- No trades generated: Likely parameter issue, return to repair
- Timeout: Code too slow, return to repair

Related Documents:
- validate_signal state: Performs backend preflight validation
- signal_validation (MCP tool): Backend tool that runs the test
- repair state: Handles failed validation results
- generate_signal state: Source of the signal code being tested

---

# validate_signal

State: Validate Signal

Purpose: Backend preflight checks for generated function. Performs static analysis and schema validation before runtime testing.

Input: Generated Python code, signal name, parameters

Process:
1. Lint generated Python code for syntax errors
2. Validate code structure matches signal_spec.json requirements
3. Check parameter types and ranges
4. Verify required columns are available
5. Check minimum history requirements

Output: JSON with validation status, errors, warnings

Uses Documents:
- strategy_validation_spec.json: Defines preflight validation checks
- signal_spec.json: Expected signal structure and meta schema
- tool_spec.json: MCP tool definitions for validation

Workflow Context:
- Previous state: generate_signal (produces code to validate)
- Next state: signal_validation if ok, repair if fails
- Fallback: Returns to repair state for corrections

Key Constraints:
- Must complete validation quickly
- Cannot skip mandatory checks
- All errors must be corrected before proceeding

Related States:
- generate_signal: Source of code being validated
- signal_validation: Runtime testing (comes after validation passes)
- repair: Handles failed validations

---

# repair

State: Repair

Purpose: Fix reported violations and re-emit function + META. Corrects errors identified by validation steps.

Input: Error report from validate_signal or signal_validation state with specific violations

Process:
1. Receive error details from validation
2. Correct the identified violations in signal definition
3. Re-generate function + META with fixes
4. Return to validation for re-check

Output: Corrected signal function and META

Workflow Context:
- Previous state: validate_signal or signal_validation (reports errors)
- Next state: validate_signal again (re-check fixes)

Related Documents:
- strategy_validation_spec.json: Defines validation rules being repaired
- signal_spec.json: Target structure for repaired code

Key Constraints:
- Must fix ONLY the reported violations
- Cannot change strategy logic or signal behavior
- Must re-emit in same format as generate_signal

---

# next_rule_or_assemble

State: Next Rule or Assemble

Purpose: Decide whether to continue generating more signals or proceed to assembly. Routes based on whether all planned signals have been generated.

Input: Current signal generation status, list of remaining signals

Process:
1. Check if more signals remain in planned_signals list
2. If yes: Route to generate_signal for next signal
3. If no: Route to assemble_package to finalize all signals

Output: JSON with state=next_rule_or_assemble, decision (more_rules_remaining or all_rules_ready)

Workflow Context:
- Previous state: signal_validation (validation complete on current signal)
- Next state: generate_signal (if more_rules_remaining) OR assemble_package (if all_rules_ready)

Related States:
- generate_signal: Called if more signals to generate
- assemble_package: Called when all signals generated
- plan_signals: Provided original rules_needed list

---

# assemble_package

State: Assemble Package

Purpose: After all rules are valid, assemble/import them so they are registered in RuleRegistry. Combines all validated signal functions into one strategy package.

Input: All validated signal functions and META objects

Process:
1. Combine all signal functions into one Python module
2. Create RuleRegistry with all signals
3. Import and register functions for runtime use
4. Generate final strategy package

Output: JSON with state=assemble_package, assembled=true, strategy_package_id

Workflow Context:
- Previous state: next_rule_or_assemble (all signals ready for assembly)
- Next state: request_backtest (prepare for backtesting)

Related Documents:
- signal_spec.json: Structure of individual signals being assembled

Key Constraints:
- All input signals must be valid and verified
- Assembly must create proper RuleRegistry
- Final package must be importable and executable

---

# request_backtest

State: Request Backtest

Purpose: Prepare structured backtest request for backend. Formats all strategy components for sending to backtesting system.

Input: Assembled strategy package, asset, timeframe(s), lookback period, risk parameters

Process:
1. Format strategy configuration for backtest request
2. Prepare data requirements (asset, timeframe, lookback)
3. Create request JSON according to tool_spec.json schema
4. Send to backend backtesting system

Output: JSON backtest request with ID, awaits backend response

Uses Documents:
- tool_spec.json: Defines request_backtest schema and parameters
- strategy_schema.json: Strategy structure being backtested

Workflow Context:
- Previous state: assemble_package (provides assembled strategy)
- Next state: backtest_results (waits for backend response)

Key Constraints:
- Request must conform to tool_spec.json schema
- Must include all required parameters
- Must wait for backend_ack before proceeding

---

# backtest_results

State: Backtest Results

Purpose: Receive backend metrics and decide pass/fail. Evaluates backtest performance against thresholds.

Input: Backtest results from backend with performance metrics (Sharpe ratio, max drawdown, win rate, etc.)

Process:
1. Receive metrics from backend
2. Compare against threshold_spec.json thresholds
3. Determine if strategy passes or fails
4. Route accordingly

Output: JSON with pass/fail decision, metrics, performance summary

Uses Documents:
- tool_spec.json: Backend response schema
- threshold_spec.json: Performance thresholds for pass/fail decision

Workflow Context:
- Previous state: request_backtest (initiated backtest)
- Next state: request_display_name if PASS, or back to collect_user_input if FAIL
- Fallback: If FAIL, user can revise strategy and restart

Key Constraints:
- Must use thresholds from threshold_spec.json for decision
- Cannot skip threshold checks
- Must make definitive pass/fail decision

Related Documents:
- threshold_spec.json: Authoritative performance thresholds
- collect_user_input state: User loops back here if FAIL

---

# request_display_name

State: Request Display Name

Purpose: Ask user for human-friendly strategy display name. Only called after PASS.

Input: None (state asks user for input)

Process:
1. Ask user for display name for the strategy
2. Validate name is non-empty, 1-50 characters
3. Accept display_name input type from collect_user_input

Output: JSON with state=request_display_name, display_name received

Workflow Context:
- Previous state: backtest_results (passed)
- Next state: Returns to collect_user_input with display_name input type

Related States:
- backtest_results: Only reached if backtest PASS
- collect_user_input: Receives display_name input type

---

# persist

State: Persist

Purpose: Persist functions and strategy config after user provides display name. Save strategy to database.

Input: Assembled strategy with display name

Process:
1. Store strategy functions to persistent storage
2. Store strategy configuration
3. Register strategy in system
4. Mark strategy as available for deployment

Output: JSON with state=persist, persist_ok=true, strategy_id

Workflow Context:
- Previous state: collect_user_input (with display_name_received)
- Next state: done (terminal success state)

Key Constraints:
- Must store complete strategy definition
- Must generate unique strategy_id
- Must ensure data consistency

---

# done

State: Done

Purpose: Terminal success state. Strategy generation complete and persisted.

Workflow Context:
- Previous state: persist (strategy persisted)
- Terminal state: No transitions out

---

# sma_cross_entry

Signal: SMA Cross Entry

Description: Detect when fast SMA crosses above slow SMA (bullish entry signal).

Parameters:
- fast (int): Fast SMA period in bars. Range: 1-500. Description: Fast SMA period in bars
- slow (int): Slow SMA period in bars. Range: 1-1000. Description: Slow SMA period in bars

Requirements:
- Input: Close price data required
- Minimum history: 2 bars needed to calculate both SMAs
- Data: OHLC candle data with Close prices

Behavior:
- Returns True when fast SMA value crosses ABOVE slow SMA value
- Used as entry signal in trend-following strategies
- Pairs with sma_cross_exit for complete entry/exit pair

Integration:
- Generated in plan_signals state to identify required indicators
- Validated in signal_validation state
- Used in generate_signal state to create trading signal functions
- Subject to strategy_validation_spec checks before deployment
- Backtest performance thresholds defined in threshold_spec

Related Signals:
- sma_cross_exit: Paired exit signal (fast SMA crosses BELOW slow SMA)
- is_above_sma: Supporting filter signal

Signal Specification:
- From: signals_metadata.json
- Type: Requires Close column
- Min history: 2 bars

---

# sma_cross_exit

Signal: SMA Cross Exit

Description: Detect when fast SMA crosses below slow SMA (bearish exit signal).

Parameters:
- fast (int): Fast SMA period in bars. Range: 1-500. Description: Fast SMA period in bars
- slow (int): Slow SMA period in bars. Range: 1-1000. Description: Slow SMA period in bars

Requirements:
- Input: Close price data required
- Minimum history: 2 bars needed to calculate both SMAs
- Data: OHLC candle data with Close prices

Behavior:
- Returns True when fast SMA value crosses BELOW slow SMA value
- Used as exit signal in trend-following strategies
- Pairs with sma_cross_entry for complete entry/exit pair

Integration:
- Generated in plan_signals state to identify required indicators
- Validated in signal_validation state
- Used in generate_signal state to create trading signal functions
- Subject to strategy_validation_spec checks before deployment
- Backtest performance thresholds defined in threshold_spec

Related Signals:
- sma_cross_entry: Paired entry signal (fast SMA crosses ABOVE slow SMA)
- is_above_sma: Supporting filter signal

Signal Specification:
- From: signals_metadata.json
- Type: Requires Close column
- Min history: 2 bars

---

# is_above_sma

Signal: Is Above SMA

Description: Check if current price is above Simple Moving Average.

Parameters:
- period (int): SMA period in bars. Range: 1-1000. Description: SMA period in bars

Requirements:
- Input: Close price data required
- Minimum history: 1 bar needed to calculate SMA
- Data: OHLC candle data with Close prices

Behavior:
- Returns True if current Close price is above SMA value
- Used as filter or confirmation signal in strategies
- Can combine with crossover signals for entry/exit confirmation

Integration:
- Generated in plan_signals state to identify required indicators
- Validated in signal_validation state
- Used in generate_signal state to create trading signal functions
- Subject to strategy_validation_spec checks before deployment

Related Signals:
- sma_cross_entry: Entry signal using SMA crossover
- sma_cross_exit: Exit signal using SMA crossover

Signal Specification:
- From: signals_metadata.json
- Type: Requires Close column
- Min history: 1 bar

---

# signal_validation

MCP Tool: Signal Validation

Name: signal_validation
Purpose: Run minimal test (50-200 bars) to confirm signals produce entries/exits without runtime errors.

Input Parameters:
- python_code (string, required): Generated signal function code
- strategy_json (string, required): Strategy configuration in JSON
- asset (string, required): Asset symbol (e.g., BTC, AAPL)
- timeframe (string, required): Trading timeframe from allowed enum
- lookback_bars (integer, required): Test window size. Range: 50-200 bars

Output Format:
- valid (boolean): Whether signal passed validation
- signal_name (string): Name of signal tested
- errors (array): List of errors if any
- warnings (array): List of warnings
- required_history (integer): Minimum bars needed
- ready_for_execution (boolean): Whether signal ready to use

When Called:
- signal_validation state: Pre-execution validation of generated signals
- validate_signal state: Backend preflight checks
- repair state: Re-testing after fixes
- strategy_validation_spec: Referenced in validation pipeline

Related Tools:
- get_reference_context: Retrieves signal definitions
- lint_and_import_python: Validates generated code syntax
- write_artifacts: Persists strategy artifacts

Error Cases Handled:
- Signal name not found in library
- Parameter value outside allowed range
- Required data columns missing
- Insufficient historical data (below min_history)
- Invalid parameter types
- Schema violations
- Runtime errors during execution

Integration:
- Part of: MCP tool definitions (tool_spec.json)
- Used by: signal_validation, validate_signal states
- Validates against: signal_spec.json schema
- Prevents: Execution of invalid signal definitions
- Ensures: Quality gates before strategy deployment

Tool Specification:
- From: tool_spec.json
- Type: MCP function tool
- Scope: Backend testing and validation

---

# validate_json_strategy

MCP Tool: Validate JSON Strategy

Name: validate_json_strategy
Purpose: Validate JSON config against Mangrove official JSON schema.

Input Parameters:
- strategy_json (string, required): Strategy configuration JSON to validate

Output: Validation result with errors/warnings if schema violations found

Related Tool:
- signal_validation: Runtime signal testing
- lint_and_import_python: Code validation

Tool Specification:
- From: tool_spec.json
- Type: MCP function tool
- Uses: strategy_schema.json for validation

---

# lint_and_import_python

MCP Tool: Lint and Import Python

Name: lint_and_import_python
Purpose: Static check + import test for generated Python file.

Input Parameters:
- python_code (string, required): Python code to validate and test import

Output: Validation result with linting errors/warnings, import test result

Related Tools:
- signal_validation: Runtime signal testing
- validate_json_strategy: JSON schema validation

Tool Specification:
- From: tool_spec.json
- Type: MCP function tool

---

# get_reference_context

MCP Tool: Get Reference Context

Name: get_reference_context
Purpose: Return authoritative reference context text (indicators, rule functions, templates).

Input Parameters:
- context_id (string, required): ID of context to retrieve

Output: Reference context text for requested ID

Used By:
- generate_signal state: Gets signal templates and examples
- Other tools: Get reference material for code generation

Tool Specification:
- From: tool_spec.json
- Type: MCP function tool

---

# write_artifacts

MCP Tool: Write Artifacts

Name: write_artifacts
Purpose: Persist strategy artifacts at given stage.

Input Parameters:
- stage (string, required): Artifact stage. Enum: ["temp", "final"]
- filename (string, required): File name to write
- contents (string, required): File contents
- filetype (string, required): File type identifier

Output: Confirmation of artifact persistence

Related Documents:
- persist state: Final artifact write
- assemble_package state: Temporary artifact writes

Tool Specification:
- From: tool_spec.json
- Type: MCP function tool

---

# signal_spec

Specification: Signal Generation Requirements

Purpose: Define schema and requirements for generated signal functions. Authoritative contract that all generated signals must conform to.

Output Contract:
- Function must take OHLC data as input
- Function must return boolean or integer array
- Function signature: def signal_name(data, params, **kwargs) -> bool | np.ndarray
- For entry signals: True = open position
- For exit signals: True = close position

Meta Schema:
- signal_name: Name of signal
- params: Parameter list with types and ranges
- requires: List of required OHLC columns
- min_history: Minimum bars needed before signal valid
- description: Human-readable description

Parameter Constraints:
- Each parameter must have: type, min, max, optional, description
- Types supported: int, float, bool, string
- Range must be specified for numeric types
- optional flag indicates if parameter is optional

Behavior Contract:
- Signal must be deterministic (same input = same output)
- Signal must handle edge cases (insufficient data, NaN values)
- Signal must not have side effects
- Signal must complete in reasonable time

Integration:
- Used by: validate_signal state (validates generated code against this)
- Used by: signal_validation tool (runtime validation)
- Referenced by: generate_signal state (target structure for code generation)
- Part of: state_machine.json state_bindings

Document Source:
- From: agentic/signal_spec.json
- Type: Specification document

---

# strategy_validation_spec

Specification: Strategy Validation Checks

Purpose: Define preflight validation checks for generated signals. Authoritative checks that strategies must pass before deployment.

Checks Include:
- Parameter type validation
- Parameter range validation
- Required columns availability
- Minimum history requirements
- Signal naming conventions
- No duplicate signals
- Entry and exit signals properly paired
- Risk parameters within acceptable range

Result Schema:
- valid (boolean): Whether all checks pass
- passed_checks (array): List of checks that passed
- failed_checks (array): List of checks that failed
- errors (array): Error messages
- warnings (array): Warning messages

When Applied:
- validate_signal state: Pre-runtime validation
- signal_validation state: Runtime confirmation
- backtest_results state: Final validation before deployment

Integration:
- Part of: state_machine.json state_bindings for validate_signal
- Used by: validate_signal state
- Referenced by: signal_validation tool

Document Source:
- From: agentic/strategy_validation_spec.json
- Type: Specification document

---

# threshold_spec

Specification: Backtest Performance Thresholds

Purpose: Define minimum performance thresholds for strategy backtest results. Determines whether backtest passes or fails.

Thresholds Defined:
- Minimum Sharpe Ratio
- Maximum Drawdown
- Minimum Win Rate
- Maximum Consecutive Losses
- Minimum Profit Factor
- Minimum Return %
- Risk/Reward Ratio minimum
- Maximum slippage allowed

Pass/Fail Logic:
- ALL thresholds must be met for PASS
- ANY threshold violated = FAIL

When Applied:
- backtest_results state: Compare actual results against thresholds
- Determines if strategy moves to request_display_name (PASS) or back to collect_user_input (FAIL)

Integration:
- Part of: state_machine.json state_bindings for backtest_results
- Used by: backtest_results state
- Referenced by: threshold_spec.json

Document Source:
- From: agentic/threshold_spec.json
- Type: Specification document

---

# state_machine_definition

Workflow: State Machine Definition

Purpose: Overall workflow structure for AI Copilot strategy generation.

Start State: collect_user_input

States:
1. collect_user_input: Initial user input collection
2. plan_signals: Derive required signals
3. generate_signal: Generate signal functions
4. validate_signal: Backend preflight validation
5. signal_validation: Runtime signal testing
6. repair: Fix validation failures
7. next_rule_or_assemble: Decide continue or finalize
8. assemble_package: Combine all signals
9. request_backtest: Prepare backtest request
10. backtest_results: Evaluate backtest performance
11. request_display_name: Get strategy display name
12. persist: Save strategy
13. done: Terminal success state

State Routes:
- collect_user_input -> plan_signals (info_sufficient)
- plan_signals -> generate_signal (have_rules)
- generate_signal -> validate_signal (emit_function_and_meta)
- validate_signal -> signal_validation (validation_ok) OR repair (validation_fail)
- signal_validation -> next_rule_or_assemble (ok) OR repair (fail)
- repair -> validate_signal (revalidated_ok)
- next_rule_or_assemble -> generate_signal (more_rules_remaining) OR assemble_package (all_rules_ready)
- assemble_package -> request_backtest (assembled)
- request_backtest -> backtest_results (backend_ack)
- backtest_results -> request_display_name (PASS) OR collect_user_input (FAIL)
- request_display_name -> collect_user_input (name_requested)
- collect_user_input -> persist (display_name_received)
- persist -> done (persist_ok)

Fallback Routes:
- Any failure -> repair (except final states)
- Backtest failure -> collect_user_input (user can revise)

Loop Routes:
- collect_user_input loops to itself for clarification

Referenced Specifications:
- signal_spec: Target structure for generated signals
- strategy_validation_spec: Validation rules
- threshold_spec: Backtest performance thresholds
- strategy_schema: JSON strategy structure

Integration:
- Defines overall AI Copilot workflow
- Coordinates all states and transitions
- Ensures quality gates at each step
- Enables strategy generation and backtesting

Document Source:
- From: context/state_machine.json
- Type: Workflow definition

---


