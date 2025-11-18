"""
Domain-specific exceptions for AI Copilot.

These exceptions provide meaningful error handling for chat operations
and integrate with the standard error handling framework.
"""


class ChatNotFoundError(Exception):
    """
    Chat record not found in database.
    
    Raised when attempting to retrieve a chat that doesn't exist.
    Maps to HTTP 404 status code.
    """
    
    def __init__(self, session_id: str):
        """
        Initialize ChatNotFoundError.
        
        Args:
            session_id: The session ID that was not found
        """
        self.session_id = session_id
        super().__init__(f"Chat not found for session: {session_id}")


class InvalidChatDataError(Exception):
    """
    Invalid chat data provided.
    
    Raised when chat data fails validation (missing required fields,
    invalid formats, etc.). Maps to HTTP 400 status code.
    """
    
    def __init__(self, message: str, field: str = None):
        """
        Initialize InvalidChatDataError.
        
        Args:
            message: Description of the validation error
            field: Optional field name that failed validation
        """
        self.field = field
        if field:
            super().__init__(f"Invalid chat data ({field}): {message}")
        else:
            super().__init__(f"Invalid chat data: {message}")

