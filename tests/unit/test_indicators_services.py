"""Unit tests for indicators service layer."""
import pytest
import pandas as pd
from MangroveApp.domains.indicators import services


class TestListSignals:
    """Test list_signals service function."""
    
    def test_list_signals_returns_dict(self):
        """Test that list_signals returns a dict with pagination."""
        result = services.list_signals()
        assert isinstance(result, dict)
        assert "signals" in result
        assert "total" in result
        assert "limit" in result
        assert "offset" in result
        assert isinstance(result["signals"], list)
        assert len(result["signals"]) > 0
    
    def test_list_signals_includes_built_in(self):
        """Test that built-in signals are included."""
        result = services.list_signals()
        signal_names = [s["name"] for s in result["signals"]]
        assert "is_above_sma" in signal_names
        assert "sma_cross_entry" in signal_names
        assert "sma_cross_exit" in signal_names
    
    def test_list_signals_has_metadata(self):
        """Test that signals have required metadata."""
        result = services.list_signals()
        for signal in result["signals"]:
            assert "name" in signal
            assert "category" in signal
            assert "metadata" in signal
            metadata = signal["metadata"]
            assert "rule_name" in metadata
            assert "description" in metadata
            assert "requires" in metadata
            assert "min_history" in metadata
            assert "params" in metadata


class TestGetSignal:
    """Test get_signal service function."""
    
    def test_get_signal_success(self):
        """Test retrieving a valid signal."""
        result = services.get_signal("is_above_sma")
        assert result is not None
        assert result["name"] == "is_above_sma"
        assert result["category"] == "built-in"
        assert "metadata" in result
    
    def test_get_signal_not_found(self):
        """Test retrieving non-existent signal."""
        from MangroveApp.domains.indicators.exceptions import SignalNotFoundError
        with pytest.raises(SignalNotFoundError):
            services.get_signal("nonexistent_signal")
    
    def test_get_signal_metadata_complete(self):
        """Test signal metadata completeness."""
        result = services.get_signal("sma_cross_entry")
        metadata = result["metadata"]
        assert metadata["rule_name"] == "sma_cross_entry"
        assert metadata["min_history"] == 2
        assert "fast" in metadata["params"]
        assert "slow" in metadata["params"]


class TestValidateSignalParams:
    """Test validate_signal_params service function."""
    
    def test_validate_valid_params(self):
        """Test validation of correct parameters."""
        result = services.validate_signal_params("is_above_sma", {"period": 20})
        assert result["valid"] is True
        assert len(result["errors"]) == 0
    
    def test_validate_missing_required_param(self):
        """Test validation with missing required parameter."""
        result = services.validate_signal_params("is_above_sma", {})
        assert result["valid"] is False
        assert "Required parameter missing" in str(result["errors"])
    
    def test_validate_wrong_param_type(self):
        """Test validation with wrong parameter type."""
        result = services.validate_signal_params("is_above_sma", {"period": "twenty"})
        assert result["valid"] is False
        assert any("wrong type" in str(e).lower() for e in result["errors"])
    
    def test_validate_param_below_minimum(self):
        """Test validation when parameter is below minimum."""
        result = services.validate_signal_params("is_above_sma", {"period": 0})
        assert result["valid"] is False
        assert any("below minimum" in str(e).lower() for e in result["errors"])
    
    def test_validate_param_above_maximum(self):
        """Test validation when parameter is above maximum."""
        result = services.validate_signal_params("is_above_sma", {"period": 2000})
        assert result["valid"] is False
        assert any("exceeds maximum" in str(e).lower() for e in result["errors"])
    
    def test_validate_signal_not_found(self):
        """Test validation for non-existent signal."""
        result = services.validate_signal_params("nonexistent", {"param": 10})
        assert result["valid"] is False
        assert "not found" in str(result["errors"]).lower()


class TestEvaluateSignal:
    """Test evaluate_signal service function."""
    
    @pytest.fixture
    def sample_data(self):
        """Fixture with sample market data."""
        return [
            {"Close": 100, "Open": 99, "High": 101, "Low": 99},
            {"Close": 102, "Open": 100, "High": 103, "Low": 100},
            {"Close": 101, "Open": 102, "High": 103, "Low": 100},
            {"Close": 103, "Open": 101, "High": 104, "Low": 101},
            {"Close": 105, "Open": 103, "High": 106, "Low": 103},
            {"Close": 104, "Open": 105, "High": 106, "Low": 104},
        ]
    
    def test_evaluate_signal_success(self, sample_data):
        """Test successful signal evaluation."""
        result = services.evaluate_signal("is_above_sma", sample_data, {"period": 2})
        assert result["success"] is True
        assert isinstance(result["result"], bool)
    
    def test_evaluate_signal_not_found(self, sample_data):
        """Test evaluation of non-existent signal."""
        result = services.evaluate_signal("nonexistent", sample_data, {})
        assert result["success"] is False
        assert "not found" in result["error"].lower()
    
    def test_evaluate_signal_invalid_params(self, sample_data):
        """Test evaluation with invalid parameters."""
        result = services.evaluate_signal("is_above_sma", sample_data, {"period": "invalid"})
        assert result["success"] is False
        assert result["error"] is not None
    
    def test_evaluate_signal_missing_column(self, sample_data):
        """Test evaluation when required column is missing."""
        data_without_close = [{"Open": 100}]
        result = services.evaluate_signal("is_above_sma", data_without_close, {"period": 2})
        assert result["success"] is False
        assert "Missing required columns" in result["error"]
    
    def test_evaluate_signal_insufficient_history(self):
        """Test evaluation with insufficient market history returns False."""
        # Create data with 2 bars but request 5-bar SMA
        minimal_data = [{"Close": 100}, {"Close": 102}]
        result = services.evaluate_signal("is_above_sma", minimal_data, {"period": 5})
        assert result["success"] is True
        assert result["result"] is False  # Should return False due to insufficient history
    
    def test_evaluate_sma_cross_signals(self, sample_data):
        """Test SMA cross signals evaluation returns boolean."""
        # Test with sufficient data
        result = services.evaluate_signal("sma_cross_entry", sample_data, {"fast": 2, "slow": 3})
        assert result["success"] is True
        # Should return Python bool, not numpy bool
        assert isinstance(result["result"], bool)

