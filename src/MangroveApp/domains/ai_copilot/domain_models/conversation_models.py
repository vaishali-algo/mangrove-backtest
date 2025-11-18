"""
Data models for AI Copilot conversation management.

This module defines the data structures used for conversation management
in the AI Copilot, including conversation metadata and API request/response models.
"""

from dataclasses import dataclass
from typing import Optional
from datetime import datetime


@dataclass
class Conversation:
    """
    Represents a conversation session with the AI Copilot.
    
    This dataclass contains the essential metadata for tracking
    conversation sessions, including OpenAI thread references
    and session management information.
    
    Attributes:
        session_id: Unique identifier for the conversation session
        openai_thread_id: OpenAI thread ID for the conversation
        title: Human-readable title for the conversation
        created_at: Timestamp when the conversation was created
        working_context: Optional JSONB context for state machine data
    """
    session_id: str
    openai_thread_id: str
    title: str
    created_at: datetime
    working_context: Optional[dict] = None


@dataclass
class ConversationResponse:
    """
    Response wrapper for conversation operations.
    
    This dataclass provides a standardized way to return conversation
    operation results, including success status and conversation data.
    
    Attributes:
        success: Whether the operation completed successfully
        conversation: Conversation data if successful, None if failed
        error: Error message if operation failed, None if successful
    """
    success: bool
    conversation: Optional[Conversation] = None
    error: Optional[str] = None


@dataclass
class ChatRequest:
    """
    Request model for chat operations.
    
    This dataclass encapsulates the data required to send
    a message in an existing conversation.
    
    Attributes:
        message: The user's message content
        session_id: Identifier for the conversation session
    """
    message: str
    session_id: str


@dataclass
class ChatResponse:
    """
    Response model for chat operations.
    
    This dataclass encapsulates the response from a chat
    operation, including the AI's response and session info.
    
    Attributes:
        success: Whether the chat operation completed successfully
        response: The AI's response content if successful
        session_id: Identifier for the conversation session
        error: Error message if operation failed, None if successful
    """
    success: bool
    response: Optional[str] = None
    session_id: Optional[str] = None
    error: Optional[str] = None


@dataclass
class Configuration:
    """
    Configuration payload for AI Copilot reference artefacts.

    Attributes:
        success: Whether the configuration was retrieved successfully
        agentic_files: Files present in the `agentic/` directory
        context_files: Files present in the `context/` directory
        prompt_files: Files present in the `prompts/` directory (excluding legacy content)
        error: Error message if retrieval failed, None if successful
    """

    success: bool
    agentic_files: list[str] | None = None
    context_files: list[str] | None = None
    prompt_files: list[str] | None = None
    error: Optional[str] = None