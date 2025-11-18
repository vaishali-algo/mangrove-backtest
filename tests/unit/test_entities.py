"""
Unit tests for AI Copilot entity models.

Tests the Chat and Conversation entity classes from db.py, including:
- Entity creation
- to_dict() conversion
- from_dict() creation
- from_db_row() creation
- Datetime serialization
- Default values
"""

import pytest
import uuid
from datetime import datetime
from MangroveApp.domains.ai_copilot.db import Chat, Conversation


@pytest.mark.fast
class TestChatEntity:
    """Test Chat entity model."""
    
    def test_chat_creation(self):
        """Test creating a Chat entity with all fields."""
        chat_id = str(uuid.uuid4())
        org_id = str(uuid.uuid4())
        user_id = str(uuid.uuid4())
        session_id = str(uuid.uuid4())
        created_at = datetime.now()
        updated_at = datetime.now()
        
        chat = Chat(
            id=chat_id,
            org_id=org_id,
            user_id=user_id,
            provider="openai",
            session_id=session_id,
            thread_id="thread_123",
            title="Test Chat",
            created_at=created_at,
            updated_at=updated_at,
            strategy_id=None,
            s3_key=None,
            working_context={"key": "value"}
        )
        
        assert chat.id == chat_id
        assert chat.org_id == org_id
        assert chat.user_id == user_id
        assert chat.provider == "openai"
        assert chat.session_id == session_id
        assert chat.thread_id == "thread_123"
        assert chat.title == "Test Chat"
        assert chat.created_at == created_at
        assert chat.updated_at == updated_at
        assert chat.strategy_id is None
        assert chat.s3_key is None
        assert chat.working_context == {"key": "value"}
    
    def test_chat_to_dict(self):
        """Test Chat.to_dict() conversion."""
        chat_id = str(uuid.uuid4())
        org_id = str(uuid.uuid4())
        user_id = str(uuid.uuid4())
        session_id = str(uuid.uuid4())
        created_at = datetime(2025, 1, 1, 12, 0, 0)
        updated_at = datetime(2025, 1, 1, 12, 30, 0)
        
        chat = Chat(
            id=chat_id,
            org_id=org_id,
            user_id=user_id,
            provider="openai",
            session_id=session_id,
            thread_id="thread_456",
            title="Test Chat",
            created_at=created_at,
            updated_at=updated_at,
            strategy_id="strat_123",
            s3_key="s3://bucket/key",
            working_context={"nested": {"data": "value"}}
        )
        
        result = chat.to_dict()
        
        assert result["id"] == chat_id
        assert result["org_id"] == org_id
        assert result["user_id"] == user_id
        assert result["provider"] == "openai"
        assert result["session_id"] == session_id
        assert result["thread_id"] == "thread_456"
        assert result["title"] == "Test Chat"
        assert result["created_at"] == "2025-01-01T12:00:00"
        assert result["updated_at"] == "2025-01-01T12:30:00"
        assert result["strategy_id"] == "strat_123"
        assert result["s3_key"] == "s3://bucket/key"
        assert result["working_context"] == {"nested": {"data": "value"}}
    
    def test_chat_from_dict(self):
        """Test Chat.from_dict() creation."""
        data = {
            "id": "chat-123",
            "org_id": "org-456",
            "user_id": "user-789",
            "provider": "openai",
            "session_id": "session-abc",
            "thread_id": "thread-def",
            "title": "From Dict Chat",
            "created_at": datetime(2025, 1, 1, 10, 0, 0),
            "updated_at": datetime(2025, 1, 1, 11, 0, 0),
            "strategy_id": "strat-xyz",
            "s3_key": "s3://test/key",
            "working_context": {"mode": "test"}
        }
        
        chat = Chat.from_dict(data)
        
        assert chat.id == "chat-123"
        assert chat.org_id == "org-456"
        assert chat.user_id == "user-789"
        assert chat.provider == "openai"
        assert chat.session_id == "session-abc"
        assert chat.thread_id == "thread-def"
        assert chat.title == "From Dict Chat"
        assert chat.created_at == data["created_at"]
        assert chat.updated_at == data["updated_at"]
        assert chat.strategy_id == "strat-xyz"
        assert chat.s3_key == "s3://test/key"
        assert chat.working_context == {"mode": "test"}
    
    def test_chat_from_db_row(self):
        """Test Chat.from_db_row() creation from database tuple."""
        created_at = datetime(2025, 1, 1, 8, 0, 0)
        updated_at = datetime(2025, 1, 1, 9, 0, 0)
        
        # Simulate database row (12 columns)
        db_row = (
            "chat-id-123",               # id
            "org-id-456",                # org_id
            "user-id-789",               # user_id
            "openai",                    # provider
            "session-id-abc",            # session_id
            "thread-id-def",             # thread_id
            "DB Row Chat",               # title
            created_at,                  # created_at
            updated_at,                  # updated_at
            "strategy-id-xyz",           # strategy_id
            "s3://bucket/key",           # s3_key
            {"db": "context"}            # working_context
        )
        
        chat = Chat.from_db_row(db_row)
        
        assert chat.id == "chat-id-123"
        assert chat.org_id == "org-id-456"
        assert chat.user_id == "user-id-789"
        assert chat.provider == "openai"
        assert chat.session_id == "session-id-abc"
        assert chat.thread_id == "thread-id-def"
        assert chat.title == "DB Row Chat"
        assert chat.created_at == created_at
        assert chat.updated_at == updated_at
        assert chat.strategy_id == "strategy-id-xyz"
        assert chat.s3_key == "s3://bucket/key"
        assert chat.working_context == {"db": "context"}
    
    def test_chat_datetime_serialization(self):
        """Test Chat datetime fields are serialized to ISO format."""
        chat = Chat(
            id="test-id",
            org_id="test-org",
            user_id="test-user",
            provider="openai",
            session_id="test-session",
            thread_id="test-thread",
            title="Test",
            created_at=datetime(2025, 3, 15, 14, 30, 45),
            updated_at=datetime(2025, 3, 15, 16, 45, 30),
        )
        
        result = chat.to_dict()
        
        assert result["created_at"] == "2025-03-15T14:30:45"
        assert result["updated_at"] == "2025-03-15T16:45:30"
        assert isinstance(result["created_at"], str)
        assert isinstance(result["updated_at"], str)
    
    def test_chat_working_context_defaults(self):
        """Test Chat working_context defaults to empty dict."""
        chat = Chat(
            id="test-id",
            org_id="test-org",
            user_id="test-user",
            provider="openai",
            session_id="test-session",
            thread_id="test-thread",
            title="Test",
            created_at=datetime.now(),
            updated_at=datetime.now(),
            working_context=None  # Pass None
        )
        
        assert chat.working_context == {}
        assert isinstance(chat.working_context, dict)
        
        result = chat.to_dict()
        assert result["working_context"] == {}


@pytest.mark.fast
class TestConversationEntity:
    """Test Conversation entity model."""
    
    def test_conversation_creation(self):
        """Test creating a Conversation entity with all fields."""
        session_id = str(uuid.uuid4())
        org_id = str(uuid.uuid4())
        user_id = str(uuid.uuid4())
        created_at = datetime.now()
        
        conversation = Conversation(
            session_id=session_id,
            thread_id="thread_789",
            title="Test Conversation",
            created_at=created_at,
            provider="openai",
            org_id=org_id,
            user_id=user_id
        )
        
        assert conversation.session_id == session_id
        assert conversation.thread_id == "thread_789"
        assert conversation.title == "Test Conversation"
        assert conversation.created_at == created_at
        assert conversation.provider == "openai"
        assert conversation.org_id == org_id
        assert conversation.user_id == user_id
    
    def test_conversation_to_dict(self):
        """Test Conversation.to_dict() conversion."""
        session_id = str(uuid.uuid4())
        org_id = str(uuid.uuid4())
        user_id = str(uuid.uuid4())
        created_at = datetime(2025, 2, 20, 10, 15, 30)
        
        conversation = Conversation(
            session_id=session_id,
            thread_id="thread_xyz",
            title="Dict Conversation",
            created_at=created_at,
            provider="openai",
            org_id=org_id,
            user_id=user_id
        )
        
        result = conversation.to_dict()
        
        assert result["session_id"] == session_id
        assert result["thread_id"] == "thread_xyz"
        assert result["title"] == "Dict Conversation"
        assert result["created_at"] == "2025-02-20T10:15:30"
        assert result["provider"] == "openai"
        assert result["org_id"] == org_id
        assert result["user_id"] == user_id
    
    def test_conversation_datetime_serialization(self):
        """Test Conversation datetime fields are serialized to ISO format."""
        conversation = Conversation(
            session_id="test-session",
            thread_id="test-thread",
            title="Test",
            created_at=datetime(2025, 4, 10, 9, 30, 15),
            provider="openai",
            org_id="test-org",
            user_id="test-user"
        )
        
        result = conversation.to_dict()
        
        assert result["created_at"] == "2025-04-10T09:30:15"
        assert isinstance(result["created_at"], str)

