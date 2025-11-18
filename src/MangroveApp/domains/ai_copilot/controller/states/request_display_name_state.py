"""
Request Display Name state implementation (stub).

This state asks the user for a human-friendly strategy display name after
a successful backtest. In Phase 1, this is a stub implementation.
"""

from typing import Dict
from ...domain_models.state_machine_models import WorkingContext, StateResult
from .base_state import BaseState


class RequestDisplayNameState(BaseState):
    """State for requesting display name (stub implementation)."""
    
    def execute(self, context: WorkingContext) -> StateResult:
        """Execute request display name logic (stub - uses default name)."""
        self._log_state_entry(context)
        
        try:
            # Use default display name for stub
            display_name = f"Strategy_{context.session_id[:8]}"
            context.metadata['display_name'] = display_name
            
            result = StateResult(
                success=True,
                next_mode="persist",
                data={"message": f"Display name set to: {display_name}", "next_action": "Persisting strategy"}
            )
            self._log_state_exit(context, result)
            return result
        except Exception as e:
            self.logger.error(f"Error in request_display_name state: {e}")
            result = StateResult(success=False, next_mode="request_display_name", data={"error": str(e)}, error=str(e))
            self._log_state_exit(context, result)
            return result

