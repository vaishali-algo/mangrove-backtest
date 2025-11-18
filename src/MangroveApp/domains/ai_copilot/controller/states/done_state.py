"""
Done state implementation (stub).

This state is the terminal success state, indicating the strategy creation
workflow is complete.
"""

from typing import Dict
from ...domain_models.state_machine_models import WorkingContext, StateResult
from .base_state import BaseState


class DoneState(BaseState):
    """Terminal success state for completed workflow."""
    
    def execute(self, context: WorkingContext) -> StateResult:
        """Execute done state logic (terminal state)."""
        self._log_state_entry(context)
        
        try:
            result = StateResult(
                success=True,
                next_mode="done",  # Stay in done state
                data={
                    "message": "Strategy creation workflow completed successfully",
                    "status": "COMPLETE",
                    "session_id": context.session_id
                }
            )
            self._log_state_exit(context, result)
            return result
        except Exception as e:
            self.logger.error(f"Error in done state: {e}")
            result = StateResult(success=False, next_mode="done", data={"error": str(e)}, error=str(e))
            self._log_state_exit(context, result)
            return result

