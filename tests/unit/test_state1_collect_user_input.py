"""
Unit tests for State 1: collect_user_input

Tests the stateless-state-machine implementation of the initial state.
Each test verifies that the state:
1. Takes WorkingContext as input
2. Updates it appropriately
3. Returns updated WorkingContext with correct next_mode
"""

import pytest
from MangroveApp.domains.ai_copilot.domain_models.state_machine_models import WorkingContext
from MangroveApp.domains.ai_copilot.controller.states.collect_user_input_state import CollectUserInputState
from MangroveApp.utils.structured_logger import get_structured_logger


@pytest.fixture
def logger():
    """Get logger instance for tests."""
    return get_structured_logger(__name__)


@pytest.fixture
def state(logger):
    """Create CollectUserInputState instance."""
    return CollectUserInputState(logger)


@pytest.fixture
def context():
    """Create initial WorkingContext."""
    return WorkingContext(
        session_id="test-session-123",
        user_id="test-user-456",
        current_mode="collect_user_input",
        strategy_request={},
        metadata={}
    )


class TestState1BasicExecution:
    """Test basic State 1 execution."""
    
    def test_state_executes_without_error(self, state, context):
        """State 1 should execute without raising exceptions."""
        context.metadata["user_message"] = "I want a BTC strategy using SMA on hourly timeframe"
        
        result = state.execute(context)
        
        assert result is not None
        assert isinstance(result, WorkingContext)
    
    def test_state_returns_working_context(self, state, context):
        """State 1 should return WorkingContext, not StateResult."""
        context.metadata["user_message"] = "BTC SMA hourly"
        
        result = state.execute(context)
        
        assert isinstance(result, WorkingContext)
        assert hasattr(result, 'session_id')
        assert hasattr(result, 'current_mode')
        assert hasattr(result, 'strategy_request')


class TestState1Parsing:
    """Test State 1 parsing logic."""
    
    def test_parses_asset_bitcoin(self, state, context):
        """State 1 should extract BTC asset."""
        context.metadata["user_message"] = "I want a bitcoin strategy"
        
        result = state.execute(context)
        
        assert result.strategy_request["asset"] == "BTC"
    
    def test_parses_asset_ethereum(self, state, context):
        """State 1 should extract ETH asset."""
        context.metadata["user_message"] = "Create an ethereum strategy"
        
        result = state.execute(context)
        
        assert result.strategy_request["asset"] == "ETH"
    
    def test_parses_timeframe_hourly(self, state, context):
        """State 1 should extract hourly timeframe."""
        context.metadata["user_message"] = "BTC strategy on hourly timeframe"
        
        result = state.execute(context)
        
        assert result.strategy_request["timeframe"] == "1h"
    
    def test_parses_timeframe_daily(self, state, context):
        """State 1 should extract daily timeframe."""
        context.metadata["user_message"] = "daily BTC strategy"
        
        result = state.execute(context)
        
        assert result.strategy_request["timeframe"] == "1d"
    
    def test_parses_indicators(self, state, context):
        """State 1 should extract technical indicators."""
        context.metadata["user_message"] = "BTC strategy using SMA and RSI"
        
        result = state.execute(context)
        
        assert "sma" in result.strategy_request["indicators"]
        assert "rsi" in result.strategy_request["indicators"]
    
    def test_parses_entry_exit_conditions(self, state, context):
        """State 1 should extract entry/exit conditions."""
        context.metadata["user_message"] = "Buy when SMA crosses, sell with stop loss"
        
        result = state.execute(context)
        
        assert "buy_signal" in result.strategy_request["entry_conditions"]
        assert "stop_loss" in result.strategy_request["exit_conditions"]


class TestState1Transitions:
    """Test State 1 transition logic."""
    
    def test_transitions_to_plan_signals_when_sufficient(self, state, context):
        """State 1 should transition to plan_signals with asset + timeframe + strategy_type."""
        context.metadata["user_message"] = "BTC mean reversion strategy on hourly timeframe"
        
        result = state.execute(context)
        
        assert result.next_mode == "plan_signals"
    
    def test_transitions_to_clarify_when_insufficient_no_asset(self, state, context):
        """State 1 should self-loop (collect_user_input) if asset is missing."""
        context.metadata["user_message"] = "I want a momentum strategy on hourly timeframe"
        
        result = state.execute(context)
        
        assert result.next_mode == "collect_user_input"
    
    def test_transitions_to_clarify_when_insufficient_no_timeframe(self, state, context):
        """State 1 should self-loop (collect_user_input) if timeframe is missing."""
        context.metadata["user_message"] = "I want a BTC mean reversion strategy"
        
        result = state.execute(context)
        
        assert result.next_mode == "collect_user_input"
    
    def test_transitions_to_clarify_when_insufficient_both_missing(self, state, context):
        """State 1 should self-loop (collect_user_input) if both asset and timeframe missing."""
        context.metadata["user_message"] = "I want a momentum strategy using SMA"
        
        result = state.execute(context)
        
        assert result.next_mode == "collect_user_input"


class TestState1ContextPreservation:
    """Test that State 1 preserves and updates context correctly."""
    
    def test_preserves_session_id(self, state, context):
        """State 1 should preserve session_id."""
        original_id = context.session_id
        context.metadata["user_message"] = "BTC hourly"
        
        result = state.execute(context)
        
        assert result.session_id == original_id
    
    def test_preserves_user_id(self, state, context):
        """State 1 should preserve user_id."""
        original_user = context.user_id
        context.metadata["user_message"] = "BTC hourly"
        
        result = state.execute(context)
        
        assert result.user_id == original_user
    
    def test_updates_strategy_request(self, state, context):
        """State 1 should update strategy_request."""
        context.metadata["user_message"] = "BTC hourly SMA strategy"
        
        result = state.execute(context)
        
        assert result.strategy_request["asset"] != ""
        assert result.strategy_request["timeframe"] != ""
    
    def test_preserves_metadata(self, state, context):
        """State 1 should preserve metadata."""
        context.metadata["user_message"] = "BTC hourly"
        context.metadata["custom_field"] = "custom_value"
        
        result = state.execute(context)
        
        assert result.metadata["custom_field"] == "custom_value"


class TestState1EdgeCases:
    """Test edge cases for State 1."""
    
    def test_handles_empty_user_message(self, state, context):
        """State 1 should handle empty user message gracefully."""
        context.metadata["user_message"] = ""
        
        result = state.execute(context)
        
        # Should stay in collect_user_input or handle gracefully
        assert result.current_mode == "collect_user_input"
        assert result.next_mode == "collect_user_input"
    
    def test_handles_missing_user_message_key(self, state, context):
        """State 1 should handle missing user_message key."""
        # Don't set user_message in metadata
        
        result = state.execute(context)
        
        assert result.current_mode == "collect_user_input"
        assert result.next_mode == "collect_user_input"
    
    def test_handles_very_long_message(self, state, context):
        """State 1 should handle very long messages."""
        long_message = "BTC hourly " + "strategy " * 1000
        context.metadata["user_message"] = long_message
        
        result = state.execute(context)
        
        assert result is not None
        assert isinstance(result, WorkingContext)
    
    def test_handles_special_characters(self, state, context):
        """State 1 should handle special characters."""
        context.metadata["user_message"] = "BTC@hourly #strategy $%^&*()"
        
        result = state.execute(context)
        
        assert result is not None
    
    def test_case_insensitive_asset_parsing(self, state, context):
        """State 1 should parse assets case-insensitively."""
        context.metadata["user_message"] = "btc strategy hourly"
        
        result = state.execute(context)
        
        assert result.strategy_request["asset"] == "BTC"


class TestState1ComplexScenarios:
    """Test complex user inputs."""
    
    def test_full_strategy_description(self, state, context):
        """State 1 should handle complete strategy description."""
        user_input = """
        I want a Bitcoin strategy that:
        - Trades on hourly timeframe
        - Uses SMA crossover for entry
        - Has a stop loss at 5%
        - Target profit of 10%
        """
        context.metadata["user_message"] = user_input
        
        result = state.execute(context)
        
        assert result.strategy_request["asset"] == "BTC"
        assert result.strategy_request["timeframe"] == "1h"
        assert "sma" in result.strategy_request["indicators"]
        assert result.next_mode == "plan_signals"
    
    def test_minimal_strategy_description(self, state, context):
        """State 1 should handle minimal but sufficient input."""
        context.metadata["user_message"] = "BTC daily mean reversion"
        
        result = state.execute(context)
        
        assert result.strategy_request["asset"] == "BTC"
        assert result.strategy_request["timeframe"] == "1d"
        assert result.next_mode == "plan_signals"
    
    def test_vague_strategy_description(self, state, context):
        """State 1 should self-loop for vague input."""
        context.metadata["user_message"] = "I want a strategy"
        
        result = state.execute(context)
        
        assert result.next_mode == "collect_user_input"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

