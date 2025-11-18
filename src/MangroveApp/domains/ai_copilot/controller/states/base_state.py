"""
Base state class for the AI Copilot state machine.

This module defines the abstract base class that all state implementations
must inherit from, providing a consistent interface and common functionality
for state execution.
"""

from abc import ABC, abstractmethod
from typing import Dict
from ...domain_models.state_machine_models import WorkingContext, StateResult


class BaseState(ABC):
    """
    Abstract base class for all state implementations.
    
    Each state represents a distinct phase in the strategy creation workflow
    and must implement the execute method to define its behavior. This base
    class provides common functionality and ensures consistent state interfaces.
    """
    
    def __init__(self, logger):
        """
        Initialize the state with a logger instance.
        
        Args:
            logger: Logger instance for structured logging of state operations
        """
        self.logger = logger
    
    @abstractmethod
    def execute(self, context: WorkingContext) -> StateResult:
        """
        Execute the state logic and return the result.
        
        This method must be implemented by all concrete state classes. It
        defines the core behavior of the state, including processing input
        data, performing state-specific operations, and determining the next
        state transition.
        
        Args:
            context: Current working context containing session state and data
            
        Returns:
            StateResult containing success status, next mode, and output data
            
        Raises:
            Exception: If state execution fails and cannot be handled gracefully
        """
        pass
    
    def _log_state_entry(self, context: WorkingContext) -> None:
        """
        Log the entry into this state with full context.
        
        Args:
            context: Current working context for logging context
        """
        self.logger.info(f"[STATE ENTRY] {self.__class__.__name__}")
        self.logger.info(f"  session_id: {context.session_id}")
        self.logger.info(f"  current_mode: {context.current_mode}")
        self.logger.info(f"  strategy_request: {context.strategy_request}")
        self.logger.info(f"  metadata: {context.metadata}")
    
    def _log_state_exit(self, context: WorkingContext, result: StateResult) -> None:
        """
        Log the exit from this state with transition details.
        
        Args:
            context: Current working context for logging context
            result: State execution result for logging outcome
        """
        self.logger.info(f"[STATE EXIT] {self.__class__.__name__}")
        self.logger.info(f"  success: {result.success}")
        self.logger.info(f"  current_mode: {context.current_mode}")
        self.logger.info(f"  next_mode: {result.next_mode}")
        self.logger.info(f"  transition: {context.current_mode} -> {result.next_mode}")
        self.logger.info(f"  data: {result.data}")
        if result.error:
            self.logger.info(f"  error: {result.error}")

