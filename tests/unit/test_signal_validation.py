"""
Unit tests for signal validation module.

Tests all validation functions:
- Syntax validation
- Metadata matching
- Execution validation
- Trade validation
- Test data generation
"""

import pytest
import pandas as pd
import numpy as np
from MangroveApp.domains.indicators.validation import (
    validate_syntax,
    validate_metadata_matches_code,
    validate_execution,
    validate_trades,
    validate_signal,
    generate_test_data,
)


# ============================================================================
# TEST DATA / FIXTURES
# ============================================================================

@pytest.fixture
def valid_signal_code():
    """Simple valid signal code that produces meaningful trades."""
    return """
@RuleRegistry.register("test_signal")
def test_signal(df: pd.DataFrame, period: int) -> bool:
    closes = df["Close"].values
    if len(closes) < period:
        return False
    sma = closes[-period:].mean()
    # Signal true when above SMA, false when below
    return float(closes[-1]) > sma
"""


@pytest.fixture
def valid_signal_params():
    """Valid metadata for test signal."""
    return {
        "rule_name": "test_signal",
        "description": "Test signal",
        "requires": ["Close"],
        "min_history": 5,
        "params": {
            "period": {
                "type": "int",
                "description": "SMA period",
                "min": 1,
                "max": 1000,
                "optional": False,
            }
        },
    }


@pytest.fixture
def test_dataframe():
    """Generate test DataFrame with OHLCV data."""
    np.random.seed(42)
    n = 100
    closes = 100 + np.cumsum(np.random.normal(0, 1, n))
    
    return pd.DataFrame({
        "Close": closes,
        "High": closes + np.abs(np.random.normal(0, 0.5, n)),
        "Low": closes - np.abs(np.random.normal(0, 0.5, n)),
        "Open": closes + np.random.normal(0, 0.5, n),
        "Volume": np.random.randint(1000000, 10000000, n),
    })


# ============================================================================
# TEST: GENERATE TEST DATA
# ============================================================================

class TestGenerateTestData:
    """Tests for test data generation."""

    def test_generates_close_column(self):
        """Test that generated data has Close column."""
        df = generate_test_data(["Close"], min_history=10)
        assert "Close" in df.columns
        assert len(df) >= 30  # min_history + 20
        assert all(isinstance(x, (int, float, np.number)) for x in df["Close"])

    def test_generates_all_required_columns(self):
        """Test that all required columns are generated."""
        df = generate_test_data(["Close", "Volume", "Open"], min_history=5)
        assert "Close" in df.columns
        assert "Volume" in df.columns
        assert "Open" in df.columns

    def test_min_history_respected(self):
        """Test that minimum history is respected."""
        df = generate_test_data(["Close"], min_history=20)
        assert len(df) >= 40  # min_history + 20

    def test_custom_num_bars(self):
        """Test custom number of bars."""
        df = generate_test_data(["Close"], min_history=10, num_bars=15)
        assert len(df) == 15

    def test_deterministic_seed(self):
        """Test that generation is deterministic (same seed)."""
        df1 = generate_test_data(["Close"], min_history=10, num_bars=20)
        df2 = generate_test_data(["Close"], min_history=10, num_bars=20)
        pd.testing.assert_frame_equal(df1, df2)


# ============================================================================
# TEST: SYNTAX VALIDATION
# ============================================================================

class TestValidateSyntax:
    """Tests for syntax validation."""

    def test_valid_syntax(self, valid_signal_code):
        """Test that valid code passes syntax validation."""
        is_valid, errors = validate_syntax(valid_signal_code)
        assert is_valid is True
        assert len(errors) == 0

    def test_syntax_error_caught(self):
        """Test that syntax errors are caught."""
        code = "def test_signal(df):\n    if x =\n        pass"  # Invalid syntax
        is_valid, errors = validate_syntax(code)
        assert is_valid is False
        assert len(errors) > 0
        assert "Syntax error" in errors[0]

    def test_no_function_definition(self):
        """Test that code without function fails."""
        code = "x = 5\ny = 10\nz = x + y"
        is_valid, errors = validate_syntax(code)
        assert is_valid is False
        assert "function definition" in errors[0].lower()

    def test_wrong_first_parameter_name(self):
        """Test that first parameter must be 'df'."""
        code = """
def test_signal(data: pd.DataFrame, period: int) -> bool:
    return True
"""
        is_valid, errors = validate_syntax(code)
        assert is_valid is False
        assert "df" in errors[0].lower()

    def test_function_with_decorators(self):
        """Test that decorated functions pass."""
        code = """
@decorator
@RuleRegistry.register("test")
def test_signal(df: pd.DataFrame, period: int) -> bool:
    return True
"""
        is_valid, errors = validate_syntax(code)
        assert is_valid is True

    def test_function_with_kwargs(self):
        """Test that functions with **kwargs pass."""
        code = """
def test_signal(df: pd.DataFrame, **kwargs) -> bool:
    return True
"""
        is_valid, errors = validate_syntax(code)
        assert is_valid is True


# ============================================================================
# TEST: METADATA MATCHING
# ============================================================================

class TestValidateMetadataMatchesCode:
    """Tests for metadata-to-code matching validation."""

    def test_metadata_matches_code(self, valid_signal_code, valid_signal_params):
        """Test that valid metadata matches code."""
        is_valid, errors = validate_metadata_matches_code(
            valid_signal_code,
            valid_signal_params,
            "test_signal"
        )
        assert is_valid is True
        assert len(errors) == 0

    def test_metadata_requires_is_list(self, valid_signal_code, valid_signal_params):
        """Test that 'requires' must be a list."""
        params = valid_signal_params.copy()
        params["requires"] = "Close"  # Wrong: should be list
        is_valid, errors = validate_metadata_matches_code(
            valid_signal_code, params, "test_signal"
        )
        assert is_valid is False
        assert any("requires" in e.lower() for e in errors)

    def test_metadata_min_history_positive(self, valid_signal_code, valid_signal_params):
        """Test that min_history must be positive."""
        params = valid_signal_params.copy()
        params["min_history"] = -5
        is_valid, errors = validate_metadata_matches_code(
            valid_signal_code, params, "test_signal"
        )
        assert is_valid is False
        assert any("min_history" in e.lower() for e in errors)

    def test_metadata_param_type_valid(self, valid_signal_code, valid_signal_params):
        """Test that parameter types must be valid."""
        params = valid_signal_params.copy()
        params["params"]["period"]["type"] = "invalid_type"
        is_valid, errors = validate_metadata_matches_code(
            valid_signal_code, params, "test_signal"
        )
        assert is_valid is False
        assert any("type" in e.lower() for e in errors)

    def test_metadata_param_min_max_constraint(self, valid_signal_code, valid_signal_params):
        """Test that parameter min < max."""
        params = valid_signal_params.copy()
        params["params"]["period"]["min"] = 1000
        params["params"]["period"]["max"] = 100
        is_valid, errors = validate_metadata_matches_code(
            valid_signal_code, params, "test_signal"
        )
        assert is_valid is False
        assert any("min" in e.lower() and "max" in e.lower() for e in errors)

    def test_undocumented_function_parameter(self, valid_signal_params):
        """Test that all function parameters must be in metadata."""
        code = """
def test_signal(df: pd.DataFrame, period: int, threshold: float) -> bool:
    return True
"""
        is_valid, errors = validate_metadata_matches_code(
            code, valid_signal_params, "test_signal"
        )
        # Should have error about 'threshold' not in metadata
        assert is_valid is False
        assert any("threshold" in e.lower() for e in errors)


# ============================================================================
# TEST: EXECUTION VALIDATION
# ============================================================================

class TestValidateExecution:
    """Tests for execution validation."""

    def test_execution_success(self, valid_signal_code, valid_signal_params, test_dataframe):
        """Test that valid code executes successfully."""
        is_valid, errors = validate_execution(
            valid_signal_code,
            test_dataframe,
            valid_signal_params
        )
        assert is_valid is True
        assert len(errors) == 0

    def test_execution_missing_column(self, valid_signal_params, test_dataframe):
        """Test that missing column error is caught."""
        code = """
def test_signal(df: pd.DataFrame, period: int) -> bool:
    return df["NonExistentColumn"].mean() > 100
"""
        is_valid, errors = validate_execution(code, test_dataframe, valid_signal_params)
        assert is_valid is False
        assert len(errors) > 0
        assert any("column" in e.lower() or "key" in e.lower() for e in errors)

    def test_execution_type_error(self, valid_signal_params, test_dataframe):
        """Test that type errors are caught."""
        code = """
def test_signal(df: pd.DataFrame, period: int) -> bool:
    return "string" + 5  # Type error
"""
        is_valid, errors = validate_execution(code, test_dataframe, valid_signal_params)
        assert is_valid is False

    def test_execution_wrong_return_type(self, valid_signal_params, test_dataframe):
        """Test that wrong return type is caught."""
        code = """
def test_signal(df: pd.DataFrame, period: int) -> bool:
    return df["Close"].mean()  # Returns float, not bool
"""
        is_valid, errors = validate_execution(code, test_dataframe, valid_signal_params)
        assert is_valid is False
        assert any("bool" in e.lower() for e in errors)

    def test_execution_with_parameters(self, test_dataframe):
        """Test execution with custom parameters."""
        code = """
def test_signal(df: pd.DataFrame, period: int) -> bool:
    return len(df) > period
"""
        params = {
            "requires": ["Close"],
            "min_history": 5,
            "params": {
                "period": {
                    "type": "int",
                    "min": 1,
                    "max": 100,
                }
            }
        }
        is_valid, errors = validate_execution(code, test_dataframe, params)
        assert is_valid is True


# ============================================================================
# TEST: TRADE VALIDATION
# ============================================================================

class TestValidateTrades:
    """Tests for trade validation."""

    def test_signal_produces_trades(self, test_dataframe):
        """Test that valid signal produces trades."""
        # Use a signal that will produce both True and False with test_dataframe
        code = """
def test_signal(df: pd.DataFrame, period: int) -> bool:
    # Compare to simple threshold instead of SMA
    closes = df["Close"].values
    return closes[-1] > 100.0  # Will be True some time, False other times
"""
        params = {
            "requires": ["Close"],
            "min_history": 1,
            "params": {
                "period": {"type": "int", "min": 1, "max": 100}
            }
        }
        is_valid, errors = validate_trades(code, test_dataframe, params)
        assert is_valid is True
        assert len(errors) == 0

    def test_signal_always_false(self, valid_signal_params, test_dataframe):
        """Test that signal always returning False fails."""
        code = """
def test_signal(df: pd.DataFrame, period: int) -> bool:
    return False
"""
        is_valid, errors = validate_trades(code, test_dataframe, valid_signal_params)
        assert is_valid is False
        assert any("never returns true" in e.lower() for e in errors)

    def test_signal_always_true(self, valid_signal_params, test_dataframe):
        """Test that signal always returning True fails."""
        code = """
def test_signal(df: pd.DataFrame, period: int) -> bool:
    return True
"""
        is_valid, errors = validate_trades(code, test_dataframe, valid_signal_params)
        assert is_valid is False
        assert any("always returns true" in e.lower() for e in errors)

    def test_signal_produces_mixed_results(self, test_dataframe):
        """Test that signal producing both True and False passes."""
        code = """
def test_signal(df: pd.DataFrame, period: int) -> bool:
    # Produces True first half, False second half
    return len(df) < 50
"""
        params = {
            "requires": ["Close"],
            "min_history": 5,
            "params": {
                "period": {
                    "type": "int",
                    "min": 1,
                    "max": 100,
                }
            }
        }
        is_valid, errors = validate_trades(code, test_dataframe, params)
        assert is_valid is True


# ============================================================================
# TEST: FULL VALIDATION ORCHESTRATION
# ============================================================================

class TestValidateSignal:
    """Tests for full signal validation orchestration."""

    def test_valid_signal_passes_all_checks(self):
        """Test that valid signal passes all validations."""
        code = """
def simple_signal(df: pd.DataFrame, period: int) -> bool:
    closes = df["Close"].values
    # Simple signal: returns True when last close > 100
    return closes[-1] > 100.0
"""
        params = {
            "rule_name": "simple_signal",
            "description": "Simple threshold signal",
            "requires": ["Close"],
            "min_history": 1,
            "params": {
                "period": {
                    "type": "int",
                    "description": "Period",
                    "min": 1,
                    "max": 100,
                }
            }
        }
        result = validate_signal(code, params, "Test signal", "simple_signal")
        assert result["valid"] is True
        assert result["syntax_valid"] is True
        assert result["metadata_valid"] is True
        assert result["execution_valid"] is True
        assert result["trades_valid"] is True
        assert len(result["errors"]) == 0

    def test_invalid_syntax_fails(self, valid_signal_params):
        """Test that invalid syntax stops validation."""
        code = "def test(x):\n    if y =\n        pass"
        result = validate_signal(code, valid_signal_params, "Test", "test_signal")
        assert result["valid"] is False
        assert result["syntax_valid"] is False

    def test_invalid_metadata_fails(self, valid_signal_code):
        """Test that invalid metadata stops validation."""
        params = {
            "requires": "Close",  # Wrong type
            "min_history": -5,    # Negative
            "params": {}
        }
        result = validate_signal(
            valid_signal_code,
            params,
            "Test",
            "test_signal"
        )
        assert result["valid"] is False
        assert result["metadata_valid"] is False

    def test_execution_failure_reported(self):
        """Test that execution failures are reported."""
        code = """
def test_signal(df: pd.DataFrame, period: int) -> bool:
    return df["NonExistent"].mean() > 0
"""
        params = {
            "requires": ["Close"],
            "min_history": 5,
            "params": {
                "period": {
                    "type": "int",
                    "min": 1,
                    "max": 100,
                }
            }
        }
        result = validate_signal(code, params, "Test", "test_signal")
        assert result["valid"] is False
        assert result["execution_valid"] is False
        assert len(result["errors"]) > 0

    def test_validation_result_structure(self, valid_signal_code, valid_signal_params):
        """Test that validation result has expected structure."""
        result = validate_signal(
            valid_signal_code,
            valid_signal_params,
            "Test",
            "test_signal"
        )
        
        expected_keys = [
            "valid",
            "syntax_valid",
            "metadata_valid",
            "execution_valid",
            "trades_valid",
            "errors",
            "warnings"
        ]
        for key in expected_keys:
            assert key in result

    def test_custom_test_data_used(self):
        """Test that custom test data is used when provided."""
        code = """
def simple_signal(df: pd.DataFrame, period: int) -> bool:
    closes = df["Close"].values
    return closes[-1] > 100.0
"""
        params = {
            "requires": ["Close"],
            "min_history": 1,
            "params": {"period": {"type": "int", "min": 1, "max": 100}}
        }
        # Custom data oscillates, should produce True and False
        custom_data = pd.DataFrame({
            "Close": [50, 90, 110, 95, 105, 85, 115, 100, 120, 80]
        })
        result = validate_signal(
            code,
            params,
            "Test",
            "test_signal",
            test_data=custom_data
        )
        # Should pass validation
        assert result["valid"] is True


# ============================================================================
# TEST: EDGE CASES
# ============================================================================

class TestEdgeCases:
    """Tests for edge cases and error conditions."""

    def test_empty_code(self):
        """Test validation of empty code."""
        result = validate_signal("", {}, "Empty", "test")
        assert result["valid"] is False

    def test_code_with_only_imports(self, valid_signal_params):
        """Test code with only imports but no function."""
        code = """
import pandas as pd
import numpy as np
"""
        result = validate_signal(code, valid_signal_params, "Test", "test_signal")
        assert result["valid"] is False

    def test_multiple_functions_uses_first(self, valid_signal_params):
        """Test that validation uses first function when multiple exist."""
        code = """
def first_func(df: pd.DataFrame, period: int) -> bool:
    return True

def second_func(df: pd.DataFrame) -> bool:
    return False
"""
        result = validate_signal(code, valid_signal_params, "Test", "first_func")
        # Should use first_func
        assert result["syntax_valid"] is True

    def test_signal_with_complex_logic(self):
        """Test signal with more complex business logic."""
        code = """
def complex_signal(df: pd.DataFrame, period: int) -> bool:
    if len(df) < period:
        return False
    
    closes = df["Close"].values
    # Use a threshold-based signal for reliability
    # Signal is True when price > 100
    return closes[-1] > 100.0
"""
        params = {
            "requires": ["Close"],
            "min_history": 5,
            "params": {"period": {"type": "int", "min": 1, "max": 100}}
        }
        result = validate_signal(code, params, "Test", "complex_signal")
        assert result["syntax_valid"] is True
        assert result["valid"] is True

