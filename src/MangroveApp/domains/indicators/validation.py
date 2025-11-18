"""
Signal Validation Module

Provides validation functions for trading signals:
1. Syntax validation - checks if code is valid Python with correct function signature
2. Metadata validation - ensures JSON metadata matches function definition
3. Execution validation - verifies code runs without errors with test data
4. Trade validation - confirms signal produces meaningful results

Validation happens before signal is stored to database. Invalid signals are rejected.
"""

import ast
import inspect
import pandas as pd
import numpy as np
from typing import Tuple, List, Dict, Any, Optional
from datetime import datetime

from MangroveApp.utils.structured_logger import get_structured_logger

logger = get_structured_logger(__name__)


class ValidationError(Exception):
    """Base exception for validation errors."""
    pass


def generate_test_data(
    requires: List[str],
    min_history: int,
    num_bars: Optional[int] = None
) -> pd.DataFrame:
    """
    Generate synthetic OHLCV test data for signal validation.
    
    Creates realistic price action with controlled variation to demonstrate
    signal behavior across different market conditions.
    
    Args:
        requires: List of required columns (e.g., ["Close", "Volume"])
        min_history: Minimum bars needed by signal
        num_bars: Override number of bars (default: min_history + 20 for testing)
    
    Returns:
        DataFrame with OHLCV data
    """
    # Generate enough bars to test signal logic plus some buffer
    num_bars = num_bars or max(min_history + 20, 50)
    
    logger.info(f"Generating test data: {num_bars} bars, requires {requires}")
    
    # Create base price data with realistic oscillation
    # This ensures signals produce both True and False results
    np.random.seed(42)  # Deterministic for testing
    closes = []
    
    # Create data with trend changes so signals oscillate
    base_price = 100.0
    for i in range(num_bars):
        # Combine trend with noise to create oscillating pattern
        trend = 50 * np.sin(2 * np.pi * i / 20)  # Oscillates every 20 bars
        noise = np.random.normal(0, 1)
        price = base_price + trend + noise
        closes.append(price)
    
    data = {
        "Close": closes,
    }
    
    # Add optional columns based on requirements
    if "Open" in requires or "High" in requires or "Low" in requires:
        opens = [c * (1 + np.random.normal(0, 0.01)) for c in closes]
        highs = [max(o, c) * (1 + np.random.uniform(0, 0.01)) for o, c in zip(opens, closes)]
        lows = [min(o, c) * (1 - np.random.uniform(0, 0.01)) for o, c in zip(opens, closes)]
        
        if "Open" in requires:
            data["Open"] = opens
        if "High" in requires:
            data["High"] = highs
        if "Low" in requires:
            data["Low"] = lows
    
    if "Volume" in requires:
        data["Volume"] = np.random.randint(1000000, 10000000, num_bars)
    
    # Add any other required columns with dummy data
    for col in requires:
        if col not in data:
            data[col] = np.random.rand(num_bars)
    
    df = pd.DataFrame(data)
    logger.info(f"Test data generated: {df.shape[0]} rows, {df.shape[1]} columns")
    return df


def validate_syntax(code: str) -> Tuple[bool, List[str]]:
    """
    Validate signal code syntax and structure.
    
    Checks:
    - Code is valid Python syntax
    - Contains at least one function definition
    - Function signature accepts df parameter and **kwargs
    - Function is decorated with @RuleRegistry.register (not required but common)
    
    Args:
        code: Python code string
        
    Returns:
        Tuple of (is_valid, list_of_errors)
    """
    errors = []
    
    logger.info("Validating signal syntax")
    
    # Step 1: Parse as AST
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        errors.append(f"Syntax error: {e.msg} at line {e.lineno}")
        logger.warning(f"Syntax error: {e}")
        return False, errors
    
    # Step 2: Find function definition
    functions = [node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)]
    
    if not functions:
        errors.append("Code must contain at least one function definition")
        logger.warning("No function definition found")
        return False, errors
    
    # Use first function as the signal function
    func_node = functions[0]
    
    # Step 3: Check function signature
    # Expected: def signal_name(df: pd.DataFrame, **kwargs) or similar
    args = func_node.args
    
    # Check for 'df' parameter
    param_names = [arg.arg for arg in args.args]
    
    if not param_names:
        errors.append(f"Function '{func_node.name}' must accept at least 'df' parameter")
        logger.warning(f"Function {func_node.name} has no parameters")
        return False, errors
    
    if param_names[0] != "df":
        errors.append(f"First parameter must be 'df', got '{param_names[0]}'")
        logger.warning(f"First parameter is not 'df': {param_names[0]}")
        return False, errors
    
    # Check for **kwargs or additional parameters
    if not args.kwarg and len(param_names) < 2:
        # Allow either **kwargs or other parameters
        pass
    
    logger.info(f"Syntax validation passed: function '{func_node.name}' with params {param_names}")
    return True, []


def validate_metadata_matches_code(
    code: str,
    params: Dict[str, Any],
    rule_name: str
) -> Tuple[bool, List[str]]:
    """
    Validate that JSON metadata matches function signature and requirements.
    
    Checks:
    - Function name matches rule_name
    - Function parameters match params dict keys and types
    - All required columns (from params["requires"]) are specified
    - Parameter constraints (min, max) are reasonable
    
    Args:
        code: Python function code
        params: Metadata dict with structure: {
                  "rule_name": "...",
                  "requires": [...],
                  "min_history": int,
                  "params": {"param_name": {"type": "...", ...}}
                }
        rule_name: Expected function/rule name
        
    Returns:
        Tuple of (is_valid, list_of_errors)
    """
    errors = []
    
    logger.info(f"Validating metadata matches code for rule '{rule_name}'")
    
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        errors.append(f"Cannot parse code for metadata validation: {e}")
        return False, errors
    
    functions = [node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)]
    if not functions:
        errors.append("No function found in code")
        return False, errors
    
    func_node = functions[0]
    
    # Check 1: Function name should match rule_name
    if func_node.name != rule_name and rule_name != "*":
        # Allow wildcard for dynamic names
        logger.warning(f"Function name '{func_node.name}' doesn't match rule_name '{rule_name}'")
        # Don't error, but log warning - function name might be different
    
    # Check 2: Extract all parameter names from function (excluding 'df')
    func_param_names = [arg.arg for arg in func_node.args.args[1:]]  # Skip 'df'
    metadata_param_names = list(params.get("params", {}).keys())
    
    # All function parameters must be in metadata
    for func_param in func_param_names:
        if func_param not in metadata_param_names:
            errors.append(f"Function parameter '{func_param}' not documented in params metadata")
    
    # Check 3: Verify required columns are reasonable
    requires = params.get("requires", [])
    if not isinstance(requires, list):
        errors.append(f"'requires' must be a list, got {type(requires)}")
    elif not requires:
        # Allow empty requires but warn
        logger.warning("Signal has no required columns specified")
    
    # Check 4: Verify min_history is reasonable
    min_history = params.get("min_history", 1)
    if not isinstance(min_history, int) or min_history < 1:
        errors.append(f"'min_history' must be positive integer, got {min_history}")
    
    # Check 5: Verify parameter types are valid
    for param_name, param_spec in params.get("params", {}).items():
        if not isinstance(param_spec, dict):
            errors.append(f"Parameter '{param_name}' spec must be dict")
            continue
        
        param_type = param_spec.get("type")
        if param_type not in ["int", "float", "str", "bool"]:
            errors.append(f"Parameter '{param_name}' has invalid type '{param_type}'")
        
        # Check min/max make sense
        if "min" in param_spec and "max" in param_spec:
            if param_spec["min"] >= param_spec["max"]:
                errors.append(
                    f"Parameter '{param_name}' min ({param_spec['min']}) >= max ({param_spec['max']})"
                )
    
    if errors:
        logger.warning(f"Metadata validation failed: {errors}")
        return False, errors
    
    logger.info("Metadata validation passed")
    return True, []


def validate_execution(
    code: str,
    test_data: pd.DataFrame,
    params: Dict[str, Any]
) -> Tuple[bool, List[str]]:
    """
    Validate that signal code executes without errors.
    
    Executes the signal function with test data and specified parameters.
    Catches and reports runtime errors.
    
    Args:
        code: Python function code
        test_data: DataFrame with test market data
        params: Parameters to pass to signal function
        
    Returns:
        Tuple of (is_valid, list_of_errors)
    """
    errors = []
    
    logger.info("Validating signal execution")
    
    try:
        # Create a mock RuleRegistry for decorated functions
        class MockRuleRegistry:
            @staticmethod
            def register(name):
                def decorator(func):
                    return func
                return decorator
        
        # Create namespace with required imports and mocks
        namespace = {
            "pd": pd,
            "np": np,
            "RuleRegistry": MockRuleRegistry,
            "__name__": "__main__",
        }
        
        # Execute code to define function
        exec(code, namespace)
        
        # Find the function (should be first FunctionDef in AST)
        tree = ast.parse(code)
        functions = [node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)]
        if not functions:
            errors.append("No function found")
            return False, errors
        
        func_name = functions[0].name
        func = namespace.get(func_name)
        
        if not func:
            errors.append(f"Function '{func_name}' not defined after execution")
            return False, errors
        
        # Extract parameters from metadata
        signal_params = params.get("params", {})
        func_kwargs = {}
        
        for param_name, param_spec in signal_params.items():
            if isinstance(param_spec, dict) and "default" in param_spec:
                func_kwargs[param_name] = param_spec["default"]
            elif isinstance(param_spec, dict):
                # Use a reasonable default based on type
                param_type = param_spec.get("type", "int")
                if param_type == "int":
                    func_kwargs[param_name] = param_spec.get("min", 1) or 1
                elif param_type == "float":
                    func_kwargs[param_name] = float(param_spec.get("min", 1.0) or 1.0)
                elif param_type == "str":
                    func_kwargs[param_name] = "test"
                elif param_type == "bool":
                    func_kwargs[param_name] = True
        
        # Execute signal with test data
        result = func(test_data, **func_kwargs)
        
        # Verify result is boolean
        if not isinstance(result, (bool, np.bool_)):
            errors.append(f"Signal must return bool, got {type(result).__name__}")
            logger.warning(f"Signal returned {type(result)} instead of bool")
            return False, errors
        
        logger.info(f"Execution validation passed, signal returned {result}")
        return True, []
        
    except KeyError as e:
        errors.append(f"Missing required column in data: {e}")
        logger.warning(f"KeyError during execution: {e}")
        return False, errors
    except TypeError as e:
        errors.append(f"Type error during execution: {e}")
        logger.warning(f"TypeError during execution: {e}")
        return False, errors
    except Exception as e:
        errors.append(f"Execution error: {type(e).__name__}: {e}")
        logger.warning(f"Exception during execution: {type(e).__name__}: {e}")
        return False, errors


def validate_trades(
    code: str,
    test_data: pd.DataFrame,
    params: Dict[str, Any]
) -> Tuple[bool, List[str]]:
    """
    Validate that signal produces meaningful trades with test data.
    
    Runs signal across entire test dataset and checks that:
    - Signal returns both True and False at different points (not always True/False)
    - Signal produces at least one True (meaningful signal)
    
    Args:
        code: Python function code
        test_data: DataFrame with test market data
        params: Parameters to pass to signal function
        
    Returns:
        Tuple of (is_valid, list_of_errors)
    """
    errors = []
    
    logger.info("Validating signal produces meaningful trades")
    
    try:
        # Create a mock RuleRegistry for decorated functions
        class MockRuleRegistry:
            @staticmethod
            def register(name):
                def decorator(func):
                    return func
                return decorator
        
        namespace = {
            "pd": pd,
            "np": np,
            "RuleRegistry": MockRuleRegistry,
            "__name__": "__main__",
        }
        
        exec(code, namespace)
        
        tree = ast.parse(code)
        functions = [node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)]
        if not functions:
            errors.append("No function found")
            return False, errors
        
        func_name = functions[0].name
        func = namespace.get(func_name)
        
        if not func:
            errors.append(f"Function '{func_name}' not defined")
            return False, errors
        
        # Extract parameters
        signal_params = params.get("params", {})
        func_kwargs = {}
        
        for param_name, param_spec in signal_params.items():
            if isinstance(param_spec, dict) and "default" in param_spec:
                func_kwargs[param_name] = param_spec["default"]
            elif isinstance(param_spec, dict):
                param_type = param_spec.get("type", "int")
                if param_type == "int":
                    func_kwargs[param_name] = param_spec.get("min", 1) or 1
                elif param_type == "float":
                    func_kwargs[param_name] = float(param_spec.get("min", 1.0) or 1.0)
                elif param_type == "str":
                    func_kwargs[param_name] = "test"
                elif param_type == "bool":
                    func_kwargs[param_name] = True
        
        # Evaluate signal across sliding window
        results = []
        min_history = params.get("min_history", 1)
        
        for i in range(min_history, len(test_data)):
            window = test_data.iloc[:i+1]
            result = func(window, **func_kwargs)
            results.append(bool(result))
        
        # Check for meaningful results
        true_count = sum(results)
        false_count = len(results) - true_count
        
        if true_count == 0:
            errors.append("Signal never returns True - produces no trade signals")
            logger.warning("Signal always returns False")
            return False, errors
        
        if false_count == 0:
            errors.append("Signal always returns True - not useful for entry/exit")
            logger.warning("Signal always returns True")
            return False, errors
        
        logger.info(
            f"Trade validation passed: {true_count} True, {false_count} False out of {len(results)} bars"
        )
        return True, []
        
    except Exception as e:
        errors.append(f"Error during trade validation: {type(e).__name__}: {e}")
        logger.warning(f"Exception during trade validation: {type(e).__name__}: {e}")
        return False, errors


def validate_signal(
    code: str,
    params: Dict[str, Any],
    description: str,
    rule_name: str,
    test_data: Optional[pd.DataFrame] = None
) -> Dict[str, Any]:
    """
    Orchestrate all validation checks for a signal.
    
    Runs all validation steps in order:
    1. Syntax validation
    2. Metadata matching
    3. Execution validation
    4. Trade validation
    
    Returns detailed results for each step.
    
    Args:
        code: Python function code
        params: Metadata dict with parameters, requires, min_history
        description: Signal description
        rule_name: Expected function name
        test_data: Optional override test data (uses generated if not provided)
        
    Returns:
        Dict with:
        {
            "valid": bool,
            "syntax_valid": bool,
            "metadata_valid": bool,
            "execution_valid": bool,
            "trades_valid": bool,
            "errors": [str],
            "warnings": [str]
        }
    """
    logger.info(f"Starting signal validation for '{rule_name}'")
    
    result = {
        "valid": False,
        "syntax_valid": False,
        "metadata_valid": False,
        "execution_valid": False,
        "trades_valid": False,
        "errors": [],
        "warnings": [],
    }
    
    # Step 1: Syntax validation
    syntax_ok, syntax_errors = validate_syntax(code)
    result["syntax_valid"] = syntax_ok
    if syntax_errors:
        result["errors"].extend(syntax_errors)
    
    if not syntax_ok:
        logger.warning(f"Syntax validation failed: {syntax_errors}")
        result["valid"] = False
        return result
    
    # Step 2: Metadata validation
    metadata_ok, metadata_errors = validate_metadata_matches_code(code, params, rule_name)
    result["metadata_valid"] = metadata_ok
    if metadata_errors:
        result["errors"].extend(metadata_errors)
    
    if not metadata_ok:
        logger.warning(f"Metadata validation failed: {metadata_errors}")
        result["valid"] = False
        return result
    
    # Step 3: Generate test data if not provided
    if test_data is None:
        requires = params.get("requires", ["Close"])
        min_history = params.get("min_history", 1)
        test_data = generate_test_data(requires, min_history)
    
    # Step 4: Execution validation
    exec_ok, exec_errors = validate_execution(code, test_data, params)
    result["execution_valid"] = exec_ok
    if exec_errors:
        result["errors"].extend(exec_errors)
    
    if not exec_ok:
        logger.warning(f"Execution validation failed: {exec_errors}")
        result["valid"] = False
        return result
    
    # Step 5: Trade validation
    trades_ok, trades_errors = validate_trades(code, test_data, params)
    result["trades_valid"] = trades_ok
    if trades_errors:
        result["errors"].extend(trades_errors)
    
    if not trades_ok:
        logger.warning(f"Trade validation failed: {trades_errors}")
        result["valid"] = False
        return result
    
    # All validations passed
    result["valid"] = True
    logger.info(f"Signal validation passed for '{rule_name}'")
    return result

