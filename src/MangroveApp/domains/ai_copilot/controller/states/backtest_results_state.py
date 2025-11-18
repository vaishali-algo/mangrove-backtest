"""
Backtest Results state implementation (stub).

This state receives backend metrics and decides if the strategy passes or fails
against predefined thresholds. In Phase 1, this is a stub implementation.
"""

from typing import Dict
from ...domain_models.state_machine_models import WorkingContext, StateResult
from .base_state import BaseState


class BacktestResultsState(BaseState):
    """State for processing backtest results (stub implementation)."""
    
    def execute(self, context: WorkingContext) -> StateResult:
        """Execute backtest results logic (stub - always passes)."""
        self._log_state_entry(context)
        
        try:
            result = StateResult(
                success=True,
                next_mode="request_display_name",
                data={"message": "Backtest passed (stub)", "next_action": "Requesting display name"}
            )
            self._log_state_exit(context, result)
            return result
        except Exception as e:
            self.logger.error(f"Error in backtest_results state: {e}")
            result = StateResult(success=False, next_mode="backtest_results", data={"error": str(e)}, error=str(e))
            self._log_state_exit(context, result)
            return result

