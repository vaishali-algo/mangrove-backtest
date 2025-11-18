"""
Tests for entity validation and domain-specific error handling.

Tests the validation methods added to Chat and Conversation entities,
and the domain-specific exceptions (ChatNotFoundError, InvalidChatDataError).
"""

import pytest
import uuid
from datetime import datetime
from MangroveApp.domains.ai_copilot.db import Chat, Conversation
from MangroveApp.domains.ai_copilot.exceptions import (
    ChatNotFoundError,
    InvalidChatDataError
)


@pytest.mark.fast
class TestChatValidation:
    """Test Chat entity validation."""
    
    def test_valid_chat_passes_validation(self):
        """Test that a valid chat passes validation."""
        chat = Chat(
            id="chat-123",
            org_id="org-123",
            user_id="user-123",
            provider="openai",
            session_id=str(uuid.uuid4()),
            thread_id="thread-123",
            title="Test Chat",
            created_at=datetime.now(),
            updated_at=datetime.now(),
            working_context={}
        )
        # Should not raise
        chat.validate()
    
    def test_missing_org_id_fails(self):
        """Test validation fails when org_id is missing."""
        chat = Chat(
            id="chat-123",
            org_id="",  # Empty
            user_id="user-123",
            provider="openai",
            session_id=str(uuid.uuid4()),
            thread_id="thread-123",
            title="Test Chat",
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        with pytest.raises(InvalidChatDataError) as exc_info:
            chat.validate()
        assert "org_id" in str(exc_info.value)
        assert exc_info.value.field == "org_id"
    
    def test_missing_user_id_fails(self):
        """Test validation fails when user_id is missing."""
        chat = Chat(
            id="chat-123",
            org_id="org-123",
            user_id="",  # Empty
            provider="openai",
            session_id=str(uuid.uuid4()),
            thread_id="thread-123",
            title="Test Chat",
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        with pytest.raises(InvalidChatDataError) as exc_info:
            chat.validate()
        assert "user_id" in str(exc_info.value)
        assert exc_info.value.field == "user_id"
    
    def test_missing_provider_fails(self):
        """Test validation fails when provider is missing."""
        chat = Chat(
            id="chat-123",
            org_id="org-123",
            user_id="user-123",
            provider="",  # Empty
            session_id=str(uuid.uuid4()),
            thread_id="thread-123",
            title="Test Chat",
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        with pytest.raises(InvalidChatDataError) as exc_info:
            chat.validate()
        assert "provider" in str(exc_info.value)
        assert exc_info.value.field == "provider"
    
    def test_missing_session_id_fails(self):
        """Test validation fails when session_id is missing."""
        chat = Chat(
            id="chat-123",
            org_id="org-123",
            user_id="user-123",
            provider="openai",
            session_id="",  # Empty
            thread_id="thread-123",
            title="Test Chat",
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        with pytest.raises(InvalidChatDataError) as exc_info:
            chat.validate()
        assert "session_id" in str(exc_info.value)
    
    def test_invalid_session_id_uuid_fails(self):
        """Test validation fails when session_id is not a valid UUID."""
        chat = Chat(
            id="chat-123",
            org_id="org-123",
            user_id="user-123",
            provider="openai",
            session_id="not-a-uuid",  # Invalid UUID
            thread_id="thread-123",
            title="Test Chat",
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        with pytest.raises(InvalidChatDataError) as exc_info:
            chat.validate()
        assert "UUID" in str(exc_info.value)
        assert exc_info.value.field == "session_id"
    
    def test_missing_title_fails(self):
        """Test validation fails when title is missing."""
        chat = Chat(
            id="chat-123",
            org_id="org-123",
            user_id="user-123",
            provider="openai",
            session_id=str(uuid.uuid4()),
            thread_id="thread-123",
            title="",  # Empty
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        with pytest.raises(InvalidChatDataError) as exc_info:
            chat.validate()
        assert "title" in str(exc_info.value)
        assert exc_info.value.field == "title"
    
    def test_title_too_long_fails(self):
        """Test validation fails when title exceeds 500 characters."""
        chat = Chat(
            id="chat-123",
            org_id="org-123",
            user_id="user-123",
            provider="openai",
            session_id=str(uuid.uuid4()),
            thread_id="thread-123",
            title="x" * 501,  # Too long
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        with pytest.raises(InvalidChatDataError) as exc_info:
            chat.validate()
        assert "500" in str(exc_info.value)
        assert exc_info.value.field == "title"
    
    def test_provider_too_long_fails(self):
        """Test validation fails when provider exceeds 100 characters."""
        chat = Chat(
            id="chat-123",
            org_id="org-123",
            user_id="user-123",
            provider="x" * 101,  # Too long
            session_id=str(uuid.uuid4()),
            thread_id="thread-123",
            title="Test Chat",
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        with pytest.raises(InvalidChatDataError) as exc_info:
            chat.validate()
        assert "100" in str(exc_info.value)
        assert exc_info.value.field == "provider"
    
    def test_working_context_not_dict_fails(self):
        """Test validation fails when working_context is not a dictionary."""
        chat = Chat(
            id="chat-123",
            org_id="org-123",
            user_id="user-123",
            provider="openai",
            session_id=str(uuid.uuid4()),
            thread_id="thread-123",
            title="Test Chat",
            created_at=datetime.now(),
            updated_at=datetime.now(),
            working_context="not-a-dict"  # Invalid type
        )
        with pytest.raises(InvalidChatDataError) as exc_info:
            chat.validate()
        assert "dictionary" in str(exc_info.value)
        assert exc_info.value.field == "working_context"


@pytest.mark.fast
class TestConversationValidation:
    """Test Conversation entity validation."""
    
    def test_valid_conversation_passes_validation(self):
        """Test that a valid conversation passes validation."""
        conv = Conversation(
            session_id=str(uuid.uuid4()),
            thread_id="thread-123",
            title="Test Conversation",
            created_at=datetime.now(),
            provider="openai",
            org_id="org-123",
            user_id="user-123"
        )
        # Should not raise
        conv.validate()
    
    def test_missing_session_id_fails(self):
        """Test validation fails when session_id is missing."""
        conv = Conversation(
            session_id="",  # Empty
            thread_id="thread-123",
            title="Test Conversation",
            created_at=datetime.now(),
            provider="openai",
            org_id="org-123",
            user_id="user-123"
        )
        with pytest.raises(InvalidChatDataError) as exc_info:
            conv.validate()
        assert "session_id" in str(exc_info.value)
    
    def test_invalid_session_id_uuid_fails(self):
        """Test validation fails when session_id is not a valid UUID."""
        conv = Conversation(
            session_id="not-a-uuid",  # Invalid UUID
            thread_id="thread-123",
            title="Test Conversation",
            created_at=datetime.now(),
            provider="openai",
            org_id="org-123",
            user_id="user-123"
        )
        with pytest.raises(InvalidChatDataError) as exc_info:
            conv.validate()
        assert "UUID" in str(exc_info.value)
        assert exc_info.value.field == "session_id"
    
    def test_missing_thread_id_fails(self):
        """Test validation fails when thread_id is missing."""
        conv = Conversation(
            session_id=str(uuid.uuid4()),
            thread_id="",  # Empty
            title="Test Conversation",
            created_at=datetime.now(),
            provider="openai",
            org_id="org-123",
            user_id="user-123"
        )
        with pytest.raises(InvalidChatDataError) as exc_info:
            conv.validate()
        assert "thread_id" in str(exc_info.value)
    
    def test_missing_title_fails(self):
        """Test validation fails when title is missing."""
        conv = Conversation(
            session_id=str(uuid.uuid4()),
            thread_id="thread-123",
            title="",  # Empty
            created_at=datetime.now(),
            provider="openai",
            org_id="org-123",
            user_id="user-123"
        )
        with pytest.raises(InvalidChatDataError) as exc_info:
            conv.validate()
        assert "title" in str(exc_info.value)


@pytest.mark.fast
class TestChatNotFoundError:
    """Test ChatNotFoundError exception."""
    
    def test_exception_message(self):
        """Test ChatNotFoundError contains session_id in message."""
        session_id = str(uuid.uuid4())
        error = ChatNotFoundError(session_id)
        
        assert session_id in str(error)
        assert error.session_id == session_id
    
    def test_exception_raised_by_get_thread_id(self, chat_data_layer, default_org, default_user):
        """Test that get_thread_id raises ChatNotFoundError for non-existent chat."""
        non_existent_session = str(uuid.uuid4())
        
        with pytest.raises(ChatNotFoundError) as exc_info:
            chat_data_layer.get_thread_id(
                session_id=non_existent_session,
                org_id=default_org["id"],
                user_id=default_user["id"]
            )
        
        assert exc_info.value.session_id == non_existent_session


@pytest.mark.fast
class TestInvalidChatDataError:
    """Test InvalidChatDataError exception."""
    
    def test_exception_with_field(self):
        """Test InvalidChatDataError with field name."""
        error = InvalidChatDataError("Value is required", field="org_id")
        
        assert "org_id" in str(error)
        assert "Value is required" in str(error)
        assert error.field == "org_id"
    
    def test_exception_without_field(self):
        """Test InvalidChatDataError without field name."""
        error = InvalidChatDataError("General validation error")
        
        assert "General validation error" in str(error)
        assert error.field is None
    
    def test_exception_raised_by_get_thread_id_invalid_uuid(
        self, chat_data_layer, default_org, default_user
    ):
        """Test that get_thread_id raises InvalidChatDataError for invalid UUID."""
        with pytest.raises(InvalidChatDataError) as exc_info:
            chat_data_layer.get_thread_id(
                session_id="not-a-uuid",
                org_id=default_org["id"],
                user_id=default_user["id"]
            )
        
        assert exc_info.value.field == "session_id"
        assert "UUID" in str(exc_info.value)

