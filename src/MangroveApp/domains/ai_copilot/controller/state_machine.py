"""
State machine coordinator for the AI Copilot strategy creation workflow.

This module implements the main state machine that orchestrates the strategy
creation process, managing state transitions, context updates, and workflow
execution based on the workflow definition in state_machine.json.
"""

import json
import logging
from pathlib import Path
from typing import Dict, Optional, Type
from .states.base_state import BaseState
from ..domain_models.state_machine_models import WorkingContext, StateResult


class StateMachine:
    """
    Main state machine coordinator for strategy creation workflow.
    
    This class loads the workflow definition, manages state transitions,
    executes states, and maintains context throughout the workflow process.
    """
    
    def __init__(self, logger: logging.Logger, mcp_client=None):
        """
        Initialize the state machine with workflow configuration.
        
        Args:
            logger: Logger instance for state machine operations
            mcp_client: Optional MCP client for states that need it
        """
        self.logger = logger
        self.mcp_client = mcp_client
        self.workflow_config = self._load_workflow_config()
        self.states: Dict[str, Type[BaseState]] = {}
        self._register_states()
    
    def _load_workflow_config(self) -> Dict:
        """
        Load workflow configuration from state_machine.json.
        
        Returns:
            Dictionary containing workflow configuration
            
        Raises:
            FileNotFoundError: If workflow configuration file is not found
            json.JSONDecodeError: If workflow configuration is invalid JSON
        """
        import os
        context_dir = os.getenv(
            "CONTEXT_DIR_PATH",
            str(Path(__file__).parent.parent.parent / "context")
        )
        workflow_path = Path(context_dir) / "state_machine.json"
        
        try:
            with open(workflow_path, 'r') as f:
                config = json.load(f)
            self.logger.info(f"Loaded workflow configuration from {workflow_path}")
            return config
        except FileNotFoundError:
            self.logger.error(f"Workflow configuration file not found: {workflow_path}")
            raise
        except json.JSONDecodeError as e:
            self.logger.error(f"Invalid JSON in workflow configuration: {e}")
            raise
    
    def _register_states(self) -> None:
        """
        Register all available state implementations.
        
        This method dynamically imports and registers state classes based on
        the workflow configuration. States are registered by their mode names.
        """
        # Import state classes dynamically to avoid circular imports
        from .states.collect_user_input_state import CollectUserInputState
        from .states.plan_signals_state import PlanSignalsState
        from .states.generate_signal_state import GenerateSignalState
        from .states.validate_signal_state import ValidateSignalState
        from .states.signal_validation_state import SignalValidationState
        from .states.repair_state import RepairState
        from .states.assemble_package_state import AssemblePackageState
        from .states.request_backtest_state import RequestBacktestState
        from .states.backtest_results_state import BacktestResultsState
        from .states.request_display_name_state import RequestDisplayNameState
        from .states.persist_state import PersistState
        from .states.done_state import DoneState
        
        # Register states by their mode names
        # NOTE: 'clarify' is handled as a self-transition within CollectUserInputState
        state_classes = {
            'collect_user_input': CollectUserInputState,
            'plan_signals': PlanSignalsState,
            'generate_signal': GenerateSignalState,
            'validate_signal': ValidateSignalState,
            'signal_validation': SignalValidationState,
            'repair': RepairState,
            'assemble_package': AssemblePackageState,
            'request_backtest': RequestBacktestState,
            'backtest_results': BacktestResultsState,
            'request_display_name': RequestDisplayNameState,
            'persist': PersistState,
            'done': DoneState,
        }
        
        self.states = state_classes
        self.logger.info(f"Registered {len(self.states)} state implementations")
    
    def execute(self, context: WorkingContext) -> WorkingContext:
        """
        Execute the current state and handle transitions.
        
        This method executes the current state based on the context's current_mode,
        handles state transitions, and updates the context accordingly.
        
        Args:
            context: Current working context containing session state
            
        Returns:
            Updated WorkingContext with new state and transitions
            
        Raises:
            ValueError: If current mode is not recognized
            Exception: If state execution fails
        """
        self.logger.info(f"=== STATE MACHINE EXECUTION START ===")
        self.logger.info(f"Session ID: {context.session_id}")
        self.logger.info(f"Current Mode: {context.current_mode}")
        self.logger.info(f"Full Context: {context}")
        
        # Handle pending state transition
        if context.next_mode:
            self.logger.info(f"=== PENDING TRANSITION ===")
            self.logger.info(f"Promoting next_mode to current_mode")
            context.current_mode = context.next_mode
            context.next_mode = ""
            self.logger.info(f"Current Mode is now: {context.current_mode}")
        
        current_mode = context.current_mode
        self.logger.info(f"Context Data: {context.__dict__}")
        
        # Validate current mode
        if current_mode not in self.states:
            error_msg = f"Unknown state mode: {current_mode}. Available states: {list(self.states.keys())}"
            self.logger.error(error_msg)
            raise ValueError(error_msg)
        
        # Get state class and create instance
        state_class = self.states[current_mode]
        self.logger.info(f"Creating state instance for: {state_class.__name__}")
        
        # Create state instance
        self.logger.info(f"Creating {state_class.__name__}")
        state_instance = state_class(self.logger)
        
        # Execute state
        try:
            self.logger.info(f"Executing state: {current_mode}")
            updated_context = state_instance.execute(context)
            self.logger.info(f"State execution completed. New Mode: {updated_context.current_mode}")
            
            # State returns updated context with new mode already set
            old_mode = current_mode
            new_mode = updated_context.current_mode
            
            # Log state transition
            self.logger.info(f"=== STATE TRANSITION ===")
            self.logger.info(f"From: {old_mode} -> To: {new_mode}")
            
            return updated_context
            
        except Exception as e:
            self.logger.error(f"=== STATE EXECUTION FAILED ===")
            self.logger.error(f"Mode: {current_mode}")
            self.logger.error(f"Error: {str(e)}")
            self.logger.error(f"Exception type: {type(e).__name__}")
            import traceback
            self.logger.error(f"Traceback: {traceback.format_exc()}")
            
            # Return context with error state on failure
            context.current_mode = current_mode  # Stay in current state on error
            context.metadata["error"] = str(e)
            context.metadata["exception_type"] = type(e).__name__
            return context
    
    def get_available_states(self) -> list:
        """
        Get list of available state modes.
        
        Returns:
            List of available state mode names
        """
        return list(self.states.keys())
    
    def get_state_transitions(self) -> Dict[str, list]:
        """
        Get state transition information from workflow configuration.
        
        Returns:
            Dictionary mapping states to their possible next states
        """
        return self.workflow_config.get('state_machine', {}).get('routes', {})
