"""
Request Backtest state implementation (stub).

This state prepares a structured backtest request for the backend.
In Phase 1, this is a stub implementation.
"""

from typing import Dict
from ...domain_models.state_machine_models import WorkingContext, StateResult
from .base_state import BaseState


class RequestBacktestState(BaseState):
    """State for requesting backtest (stub implementation)."""
    
    def execute(self, context: WorkingContext) -> StateResult:
        """Execute request backtest logic (stub - transitions to next state)."""
        self._log_state_entry(context)
        
        try:
            result = StateResult(
                success=True,
                next_mode="backtest_results",
                data={"message": "Backtest requested (stub)", "next_action": "Processing backtest results"}
            )
            self._log_state_exit(context, result)
            return result
        except Exception as e:
            self.logger.error(f"Error in request_backtest state: {e}")
            result = StateResult(success=False, next_mode="request_backtest", data={"error": str(e)}, error=str(e))
            self._log_state_exit(context, result)
            return result

