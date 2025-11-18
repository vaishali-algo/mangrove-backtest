"""
Data models for the AI Copilot state machine workflow.

This module defines the core data structures used throughout the state machine
implementation, including WorkingContext for session state management and
StateResult for encapsulating state execution outcomes.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class WorkingContext:
    """
    Maintains the working state and context for a strategy creation session.
    
    This dataclass serves as the central state container for the entire
    strategy creation workflow, persisting user inputs, intermediate results,
    and metadata across state transitions.
    
    Attributes:
        session_id: Unique identifier for the session
        user_id: Optional user identifier for multi-user scenarios
        current_mode: Current state in the workflow (e.g., 'collect_user_input')
        next_mode: Next state to transition to (empty if no pending transition)
        strategy_request: User's strategy request details and parsed information
        clarification_answers: Answers to clarification questions from user
        rules_needed: List of required signal function names (entry + exit rules)
        generated_rules: Generated signal functions with their metadata
        metadata: Additional session metadata and configuration
    
    State Transition Logic:
        - If next_mode is empty: execute current_mode
        - If next_mode is set:
            1. Set current_mode = next_mode
            2. Clear next_mode (set to empty string)
            3. Execute current_mode
    """
    session_id: str
    user_id: Optional[str] = None
    current_mode: str = "collect_user_input"
    next_mode: str = ""
    strategy_request: Dict = field(default_factory=dict)
    clarification_answers: Dict = field(default_factory=dict)
    rules_needed: List[str] = field(default_factory=list)
    generated_rules: Dict = field(default_factory=dict)
    metadata: Dict = field(default_factory=dict)


@dataclass
class StateResult:
    """
    Encapsulates the result of a state execution.
    
    This dataclass provides a standardized way to return results from state
    executions, including success status, next state transitions, output data,
    and error information.
    
    Attributes:
        success: Whether the state executed successfully
        next_mode: The next state to transition to
        data: Output data from the state execution
        error: Error message if execution failed, None if successful
    """
    success: bool
    next_mode: str
    data: Dict
    error: Optional[str] = None

