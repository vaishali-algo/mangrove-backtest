"""
Data models package for AI Copilot state machine.

This package contains the core data structures used throughout the state machine
implementation.
"""

from .state_machine_models import WorkingContext, StateResult
from .conversation_models import Conversation, ConversationResponse, ChatRequest, ChatResponse, Configuration

__all__ = ['WorkingContext', 'StateResult', 'Conversation', 'ConversationResponse', 'ChatRequest', 'ChatResponse', 'Configuration']

