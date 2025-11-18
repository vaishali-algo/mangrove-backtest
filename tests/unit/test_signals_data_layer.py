"""
Unit tests for Signal entity and SignalDataLayer (Story 5.1) - global, immutable signals

Notes:
- Signals are global (no org_id)
- No update/deprecate/increment operations supported
- Tests marked as @pytest.mark.slow due to database operations
"""

import pytest
from datetime import datetime
from uuid import uuid4

from MangroveApp.domains.indicators.domain_models.entities import Signal
from MangroveApp.domains.indicators.db import SignalDataLayer
from MangroveApp.domains.indicators.exceptions import (
    SignalNotFoundError,
    DuplicateSignalError,
    InvalidSignalError,
)


class TestSignalEntity:
    """Tests for Signal entity model (no database required)."""

    def test_signal_creation_valid(self):
        signal = Signal(
            id=str(uuid4()),
            name="sma_cross",
            code="def sma_cross(data, fast=10, slow=20): pass",
            params={"fast": 10, "slow": 20},
            description="SMA crossover signal",
            usage_count=0,
            created_at=datetime.now(),
        )
        assert signal.name == "sma_cross"
        assert signal.usage_count == 0

    def test_signal_to_dict(self):
        now = datetime.now()
        signal = Signal(
            id=str(uuid4()),
            name="test_signal",
            code="code",
            params={"key": "value"},
            description="test",
            usage_count=5,
            created_at=now,
        )
        data = signal.to_dict()
        assert data["name"] == "test_signal"
        assert data["usage_count"] == 5
        assert isinstance(data["created_at"], str)

    def test_signal_from_dict(self):
        now = datetime.now()
        data = {
            "id": str(uuid4()),
            "name": "from_dict_signal",
            "code": "code",
            "params": {"param": 1},
            "description": "description",
            "usage_count": 0,
            "created_at": now,
        }
        signal = Signal.from_dict(data)
        assert signal.name == "from_dict_signal"

    def test_signal_from_dict_missing_required_field(self):
        data = {
            "id": str(uuid4()),
            "name": "test",
            # missing 'code'
        }
        with pytest.raises(ValueError):
            Signal.from_dict(data)

    def test_signal_validate_valid(self):
        signal = Signal(
            id=str(uuid4()),
            name="valid_signal",
            code="code",
            params={},
            description="desc",
            usage_count=0,
            created_at=datetime.now(),
        )
        signal.validate()

    def test_signal_validate_name_not_lowercase(self):
        signal = Signal(
            id=str(uuid4()),
            name="MySignal",
            code="code",
            params={},
            description="desc",
            usage_count=0,
            created_at=datetime.now(),
        )
        with pytest.raises(ValueError, match="lowercase"):
            signal.validate()

    def test_signal_validate_name_with_spaces(self):
        signal = Signal(
            id=str(uuid4()),
            name="my signal",
            code="code",
            params={},
            description="desc",
            usage_count=0,
            created_at=datetime.now(),
        )
        with pytest.raises(ValueError, match="spaces"):
            signal.validate()

    def test_signal_increment_usage(self):
        signal = Signal(
            id=str(uuid4()),
            name="signal",
            code="code",
            params={},
            description="desc",
            usage_count=5,
            created_at=datetime.now(),
        )
        signal.increment_usage()
        assert signal.usage_count == 6


@pytest.mark.slow
class TestSignalDataLayerCreate:
    """Tests for SignalDataLayer.create_signal()."""

    def test_create_signal_success(self, signal_data_layer, clean_signals_table, test_db_conn):
        """Test successful signal creation."""
        signal = signal_data_layer.create_signal(
            name="test_signal",
            code="def test_signal(): pass",
            params={"param1": "value1"},
            description="Test signal",
        )
        assert signal.name == "test_signal"
        assert signal.code == "def test_signal(): pass"
        assert signal.params == {"param1": "value1"}
        assert signal.description == "Test signal"
        assert signal.usage_count == 0
        assert signal.id is not None

    def test_create_signal_name_normalized_lowercase(self, signal_data_layer, clean_signals_table, test_db_conn):
        """Test signal name is normalized to lowercase."""
        signal = signal_data_layer.create_signal(
            name="TestSignal",  # Mixed case
            code="code",
            params={},
            description="desc",
        )
        assert signal.name == "testsignal"

    def test_create_signal_duplicate_name_fails(self, signal_data_layer, clean_signals_table, test_db_conn):
        """Test creating signal with duplicate name fails."""
        signal_data_layer.create_signal(
            name="duplicate_signal",
            code="code",
            params={},
            description="desc",
        )
        # Try to create another with same name
        with pytest.raises(DuplicateSignalError):
            signal_data_layer.create_signal(
                name="duplicate_signal",
                code="code2",
                params={},
                description="desc2",
            )


@pytest.mark.slow
class TestSignalDataLayerRetrieve:
    """Tests for SignalDataLayer get methods."""

    def test_get_signal_by_name_success(self, signal_data_layer, clean_signals_table, test_db_conn):
        """Test getting signal by name."""
        created = signal_data_layer.create_signal(
            name="find_me",
            code="code",
            params={"key": "val"},
            description="desc",
        )
        
        found = signal_data_layer.get_signal_by_name("find_me")
        assert found.id == created.id
        assert found.name == "find_me"

    def test_get_signal_by_name_case_insensitive(self, signal_data_layer, clean_signals_table, test_db_conn):
        """Test getting signal by name is case-insensitive."""
        signal_data_layer.create_signal(
            name="lowercase",
            code="code",
            params={},
            description="desc",
        )
        
        found = signal_data_layer.get_signal_by_name("LOWERCASE")
        assert found.name == "lowercase"

    def test_get_signal_by_name_not_found(self, signal_data_layer, clean_signals_table, test_db_conn):
        """Test getting non-existent signal raises error."""
        with pytest.raises(SignalNotFoundError):
            signal_data_layer.get_signal_by_name("nonexistent")

    def test_get_signal_by_id_success(self, signal_data_layer, clean_signals_table, test_db_conn):
        """Test getting signal by ID."""
        created = signal_data_layer.create_signal(
            name="signal",
            code="code",
            params={},
            description="desc",
        )
        
        found = signal_data_layer.get_signal_by_id(created.id)
        assert found.id == created.id

    def test_get_signal_by_id_not_found(self, signal_data_layer, clean_signals_table, test_db_conn):
        """Test getting non-existent signal by ID."""
        fake_id = str(uuid4())
        with pytest.raises(SignalNotFoundError):
            signal_data_layer.get_signal_by_id(fake_id)


@pytest.mark.slow
class TestSignalDataLayerList:
    """Tests for SignalDataLayer.list_signals()."""

    def test_list_signals_empty(self, signal_data_layer, clean_signals_table, test_db_conn):
        """Test listing signals when table is empty."""
        result = signal_data_layer.list_signals()
        assert result["signals"] == []
        assert result["total"] == 0

    def test_list_signals_with_pagination(self, signal_data_layer, clean_signals_table, test_db_conn):
        """Test listing signals with pagination."""
        # Create 3 signals
        for i in range(3):
            signal_data_layer.create_signal(
                name=f"signal_{i}",
                code="code",
                params={},
                description="desc",
            )
        
        result = signal_data_layer.list_signals(limit=2, offset=0)
        assert len(result["signals"]) == 2
        assert result["total"] == 3
        
        # Test offset
        result2 = signal_data_layer.list_signals(limit=2, offset=2)
        assert len(result2["signals"]) == 1
        assert result2["total"] == 3


@pytest.mark.slow
class TestSignalDataLayerSearch:
    """Tests for SignalDataLayer.search_signals()."""

    def test_search_by_name_exact_match(self, signal_data_layer, clean_signals_table, test_db_conn):
        """Test searching by name (exact match)."""
        signal_data_layer.create_signal(
            name="sma_cross_entry",
            code="code",
            params={},
            description="SMA crossover entry signal",
        )
        
        result = signal_data_layer.search_signals("sma_cross_entry", search_type="name")
        assert result["total"] == 1
        assert result["signals"][0].name == "sma_cross_entry"

    def test_search_by_keywords(self, signal_data_layer, clean_signals_table, test_db_conn):
        """Test searching by keywords in description."""
        signal_data_layer.create_signal(
            name="signal1",
            code="code",
            params={},
            description="This is a momentum indicator signal",
        )
        
        result = signal_data_layer.search_signals("momentum", search_type="keywords")
        assert result["total"] == 1

    def test_search_by_params(self, signal_data_layer, clean_signals_table, test_db_conn):
        """Test searching by params keys."""
        signal_data_layer.create_signal(
            name="rsi_signal",
            code="code",
            params={"period": 14, "threshold": 70},
            description="RSI signal",
        )
        
        result = signal_data_layer.search_signals("period", search_type="params")
        assert result["total"] == 1


@pytest.mark.slow
class TestSignalDataLayerDelete:
    """Tests for SignalDataLayer.delete_signal()."""

    def test_delete_signal(self, signal_data_layer, clean_signals_table, test_db_conn):
        """Test hard deleting a signal."""
        signal = signal_data_layer.create_signal(
            name="delete_me",
            code="code",
            params={},
            description="desc",
        )
        
        deleted = signal_data_layer.delete_signal(signal.id)
        assert deleted is True
        
        # Verify it's gone
        with pytest.raises(SignalNotFoundError):
            signal_data_layer.get_signal_by_id(signal.id)


@pytest.mark.slow
class TestSignalDataLayerLoadAll:
    """Tests for SignalDataLayer.load_all_signals()."""

    def test_load_all_signals(self, signal_data_layer, clean_signals_table, test_db_conn):
        """Test loading all signals from database."""
        # Create multiple signals
        for i in range(3):
            signal_data_layer.create_signal(
                name=f"signal_{i}",
                code="code",
                params={},
                description="desc",
            )
        
        signals = signal_data_layer.load_all_signals()
        assert len(signals) == 3
        assert all(isinstance(s, Signal) for s in signals)
        
        # Verify all signals are present
        names = {s.name for s in signals}
        assert names == {"signal_0", "signal_1", "signal_2"}


@pytest.mark.slow
class TestSignalRegistrationAndMetadata:
    """Tests that verify signals are registered in RuleRegistry and metadata is loaded from DB."""

    def test_signal_registered_in_rule_registry(self, signal_data_layer, clean_signals_table, test_db_conn):
        """Test that signal code from database is executed and registered in RuleRegistry."""
        from MangroveApp.domains.indicators.registry import RuleRegistry
        import pandas as pd
        
        # Create a signal with actual executable code
        signal_code = """@RuleRegistry.register("test_registered_signal")
def test_registered_signal(df: pd.DataFrame, threshold: float) -> bool:
    return df["Close"].iloc[-1] > threshold
"""
        
        signal = signal_data_layer.create_signal(
            name="test_registered_signal",
            code=signal_code,
            params={
                "rule_name": "test_registered_signal",
                "description": "Test signal that checks if close > threshold",
                "requires": ["Close"],
                "min_history": 1,
                "params": {
                    "threshold": {
                        "type": "float",
                        "description": "Price threshold",
                        "optional": False
                    }
                }
            },
            description="Test signal that checks if close > threshold",
        )
        
        # Reload signals metadata (this should execute code and register function)
        from MangroveApp.domains.indicators.services import load_signals_metadata
        load_signals_metadata()
        
        # Verify signal is registered in RuleRegistry
        assert "test_registered_signal" in RuleRegistry._registry
        assert callable(RuleRegistry._registry["test_registered_signal"])
        
        # Verify we can actually call it
        test_df = pd.DataFrame({"Close": [100, 101, 102, 103]})
        rule = {"type": "test_registered_signal", "params": {"threshold": 100.0}}
        result = RuleRegistry.evaluate(rule, test_df)
        # Convert numpy bool to Python bool if needed
        if hasattr(result, 'item'):
            result = result.item()
        assert result is True  # 103 > 100
        
        # Test with lower threshold
        rule2 = {"type": "test_registered_signal", "params": {"threshold": 105.0}}
        result2 = RuleRegistry.evaluate(rule2, test_df)
        # Convert numpy bool to Python bool if needed
        if hasattr(result2, 'item'):
            result2 = result2.item()
        assert result2 is False  # 103 < 105

    def test_signal_metadata_loaded_from_db(self, signal_data_layer, clean_signals_table, test_db_conn):
        """Test that signal metadata (JSON) is loaded from database into metadata cache."""
        from MangroveApp.domains.indicators.services import load_signals_metadata, _signal_metadata_cache
        
        # Create signal with full metadata structure
        full_metadata = {
            "rule_name": "test_metadata_signal",
            "description": "Signal for testing metadata loading",
            "requires": ["Close", "Volume"],
            "min_history": 5,
            "params": {
                "period": {
                    "type": "int",
                    "description": "Period for calculation",
                    "min": 1,
                    "max": 100,
                    "optional": False
                },
                "multiplier": {
                    "type": "float",
                    "description": "Multiplier value",
                    "optional": True
                }
            }
        }
        
        signal = signal_data_layer.create_signal(
            name="test_metadata_signal",
            code="def test_metadata_signal(): pass",
            params=full_metadata,
            description="Signal for testing metadata loading",
        )
        
        # Reload signals metadata
        load_signals_metadata()
        
        # Verify metadata is loaded in cache
        assert "test_metadata_signal" in _signal_metadata_cache
        metadata = _signal_metadata_cache["test_metadata_signal"]
        
        # Verify all metadata fields are present
        assert metadata["rule_name"] == "test_metadata_signal"
        assert metadata["description"] == "Signal for testing metadata loading"
        assert metadata["requires"] == ["Close", "Volume"]
        assert metadata["min_history"] == 5
        assert "period" in metadata["params"]
        assert "multiplier" in metadata["params"]
        assert metadata["params"]["period"]["type"] == "int"
        assert metadata["params"]["period"]["min"] == 1
        assert metadata["params"]["period"]["max"] == 100

    def test_built_in_signals_still_available(self, signal_data_layer, clean_signals_table, test_db_conn):
        """Test that built-in signals are still available after loading from DB."""
        from MangroveApp.domains.indicators.services import load_signals_metadata, _signal_metadata_cache
        from MangroveApp.domains.indicators.registry import RuleRegistry
        
        # Reload signals metadata
        load_signals_metadata()
        
        # Verify built-in signals are in the metadata cache
        assert "is_above_sma" in _signal_metadata_cache
        assert "sma_cross_entry" in _signal_metadata_cache
        assert "sma_cross_exit" in _signal_metadata_cache
        
        # Verify built-in signals are registered
        assert "is_above_sma" in RuleRegistry._registry
        assert "sma_cross_entry" in RuleRegistry._registry
        assert "sma_cross_exit" in RuleRegistry._registry
        
        # Verify we can call a built-in signal
        import pandas as pd
        import numpy as np
        test_df = pd.DataFrame({"Close": [100, 101, 102, 103, 104]})
        rule = {"type": "is_above_sma", "params": {"period": 3}}
        result = RuleRegistry.evaluate(rule, test_df)
        # Convert numpy bool to Python bool if needed
        if hasattr(result, 'item'):
            result = result.item()
        assert isinstance(result, bool)
