"""
Unit tests for ChatDataLayer.

Tests all CRUD operations of ChatDataLayer with actual database interactions:
- create_chat
- get_chat_by_id
- get_chat_by_session
- list_chats_by_user
- get_latest_chat
- get_thread_id
- update_chat_title
- update_working_context

All tests marked as @pytest.mark.slow due to database operations.
"""

import pytest
import uuid
from datetime import datetime
from MangroveApp.domains.ai_copilot.db import Chat, Conversation
from MangroveApp.domains.ai_copilot.exceptions import ChatNotFoundError, InvalidChatDataError


@pytest.mark.slow
class TestCreateChat:
    """Test ChatDataLayer.create_chat() method."""
    
    def test_create_chat_success(self, chat_data_layer, sample_chat_data, clean_chats_table, test_db_conn):
        """Test creating a chat successfully."""
        chat = chat_data_layer.create_chat(**sample_chat_data)
        
        assert chat.id is not None
        assert chat.org_id == sample_chat_data["org_id"]
        assert chat.user_id == sample_chat_data["user_id"]
        assert chat.provider == sample_chat_data["provider"]
        assert chat.session_id == sample_chat_data["session_id"]
        assert chat.thread_id == sample_chat_data["thread_id"]
        assert chat.title == sample_chat_data["title"]
        assert chat.created_at is not None
        assert chat.updated_at is not None
        assert chat.working_context == sample_chat_data["working_context"]
    
    def test_create_chat_returns_entity(self, chat_data_layer, sample_chat_data, clean_chats_table, test_db_conn):
        """Test create_chat returns Chat entity."""
        chat = chat_data_layer.create_chat(**sample_chat_data)
        
        assert isinstance(chat, Chat)
        assert hasattr(chat, 'to_dict')
    
    def test_create_chat_with_working_context(self, chat_data_layer, sample_chat_data, clean_chats_table, test_db_conn):
        """Test creating chat with complex JSONB working_context."""
        complex_context = {
            "mode": "test",
            "nested": {"level1": {"level2": "value"}},
            "array": [1, 2, 3],
            "metadata": {"key": "value"}
        }
        sample_chat_data["working_context"] = complex_context
        
        chat = chat_data_layer.create_chat(**sample_chat_data)
        
        assert chat.working_context == complex_context
    
    def test_create_chat_default_working_context(self, chat_data_layer, sample_chat_data, clean_chats_table, test_db_conn):
        """Test creating chat with None working_context defaults to empty dict."""
        sample_chat_data["working_context"] = None
        
        chat = chat_data_layer.create_chat(**sample_chat_data)
        
        assert chat.working_context == {}
    
    def test_create_chat_database_persistence(self, chat_data_layer, sample_chat_data, clean_chats_table, test_db_conn):
        """Test chat is actually persisted in database."""
        chat = chat_data_layer.create_chat(**sample_chat_data)
        
        # Query database directly
        cur = test_db_conn.cursor()
        cur.execute("SELECT id, session_id, thread_id FROM chats WHERE id = %s::uuid", (chat.id,))
        row = cur.fetchone()
        cur.close()
        
        assert row is not None
        assert str(row[0]) == chat.id
        assert str(row[1]) == chat.session_id
        assert row[2] == chat.thread_id


@pytest.mark.slow
class TestGetChatById:
    """Test ChatDataLayer.get_chat_by_id() method."""
    
    def test_get_chat_by_id_exists(self, chat_data_layer, sample_chat_data, clean_chats_table, test_db_conn):
        """Test retrieving existing chat by ID."""
        created_chat = chat_data_layer.create_chat(**sample_chat_data)
        
        retrieved_chat = chat_data_layer.get_chat_by_id(created_chat.id)
        
        assert retrieved_chat is not None
        assert retrieved_chat.id == created_chat.id
        assert retrieved_chat.session_id == created_chat.session_id
        assert retrieved_chat.thread_id == created_chat.thread_id
        assert retrieved_chat.title == created_chat.title
    
    def test_get_chat_by_id_not_exists(self, chat_data_layer, clean_chats_table, test_db_conn):
        """Test retrieving non-existent chat returns None."""
        non_existent_id = str(uuid.uuid4())
        
        result = chat_data_layer.get_chat_by_id(non_existent_id)
        
        assert result is None
    
    def test_get_chat_by_id_invalid_uuid(self, chat_data_layer, clean_chats_table, test_db_conn):
        """Test invalid UUID format is handled gracefully."""
        with pytest.raises(Exception):
            chat_data_layer.get_chat_by_id("invalid-uuid")


@pytest.mark.slow
class TestGetChatBySession:
    """Test ChatDataLayer.get_chat_by_session() method."""
    
    def test_get_chat_by_session_exists(self, chat_data_layer, sample_chat_data, clean_chats_table, test_db_conn):
        """Test retrieving chat by session_id."""
        created_chat = chat_data_layer.create_chat(**sample_chat_data)
        
        retrieved_chat = chat_data_layer.get_chat_by_session(
            session_id=created_chat.session_id,
            org_id=sample_chat_data["org_id"],
            user_id=sample_chat_data["user_id"]
        )
        
        assert retrieved_chat is not None
        assert retrieved_chat.session_id == created_chat.session_id
        assert retrieved_chat.id == created_chat.id
    
    def test_get_chat_by_session_not_exists(self, chat_data_layer, sample_chat_data, clean_chats_table, test_db_conn):
        """Test retrieving non-existent session returns None."""
        non_existent_session = str(uuid.uuid4())
        
        result = chat_data_layer.get_chat_by_session(
            session_id=non_existent_session,
            org_id=sample_chat_data["org_id"],
            user_id=sample_chat_data["user_id"]
        )
        
        assert result is None
    
    def test_get_chat_by_session_wrong_org(self, chat_data_layer, sample_chat_data, clean_chats_table, test_db_conn):
        """Test multi-tenancy: wrong org_id should not find chat."""
        created_chat = chat_data_layer.create_chat(**sample_chat_data)
        wrong_org_id = str(uuid.uuid4())
        
        result = chat_data_layer.get_chat_by_session(
            session_id=created_chat.session_id,
            org_id=wrong_org_id,
            user_id=sample_chat_data["user_id"]
        )
        
        assert result is None
    
    def test_get_chat_by_session_wrong_user(self, chat_data_layer, sample_chat_data, clean_chats_table, test_db_conn):
        """Test multi-tenancy: wrong user_id should not find chat."""
        created_chat = chat_data_layer.create_chat(**sample_chat_data)
        wrong_user_id = str(uuid.uuid4())
        
        result = chat_data_layer.get_chat_by_session(
            session_id=created_chat.session_id,
            org_id=sample_chat_data["org_id"],
            user_id=wrong_user_id
        )
        
        assert result is None


@pytest.mark.slow
class TestListChatsByUser:
    """Test ChatDataLayer.list_chats_by_user() method."""
    
    def test_list_chats_empty(self, chat_data_layer, sample_chat_data, clean_chats_table, test_db_conn):
        """Test listing chats when none exist returns empty list."""
        result = chat_data_layer.list_chats_by_user(
            org_id=sample_chat_data["org_id"],
            user_id=sample_chat_data["user_id"]
        )
        
        assert result == []
        assert isinstance(result, list)
    
    def test_list_chats_single(self, chat_data_layer, sample_chat_data, clean_chats_table, test_db_conn):
        """Test listing single chat."""
        created_chat = chat_data_layer.create_chat(**sample_chat_data)
        
        result = chat_data_layer.list_chats_by_user(
            org_id=sample_chat_data["org_id"],
            user_id=sample_chat_data["user_id"]
        )
        
        assert len(result) == 1
        assert result[0].session_id == created_chat.session_id
    
    def test_list_chats_multiple(self, chat_data_layer, sample_chat_data, clean_chats_table, test_db_conn):
        """Test listing multiple chats in DESC order (newest first)."""
        # Create 3 chats
        chat1 = chat_data_layer.create_chat(**sample_chat_data)
        
        sample_chat_data["session_id"] = str(uuid.uuid4())
        sample_chat_data["thread_id"] = f"thread_{uuid.uuid4().hex[:8]}"
        sample_chat_data["title"] = "Second Chat"
        chat2 = chat_data_layer.create_chat(**sample_chat_data)
        
        sample_chat_data["session_id"] = str(uuid.uuid4())
        sample_chat_data["thread_id"] = f"thread_{uuid.uuid4().hex[:8]}"
        sample_chat_data["title"] = "Third Chat"
        chat3 = chat_data_layer.create_chat(**sample_chat_data)
        
        result = chat_data_layer.list_chats_by_user(
            org_id=sample_chat_data["org_id"],
            user_id=sample_chat_data["user_id"]
        )
        
        assert len(result) == 3
        # Verify DESC order (newest first)
        assert result[0].session_id == chat3.session_id
        assert result[1].session_id == chat2.session_id
        assert result[2].session_id == chat1.session_id
    
    def test_list_chats_pagination(self, chat_data_layer, sample_chat_data, clean_chats_table, test_db_conn):
        """Test pagination with limit and offset."""
        # Create 5 chats
        for i in range(5):
            sample_chat_data["session_id"] = str(uuid.uuid4())
            sample_chat_data["thread_id"] = f"thread_{uuid.uuid4().hex[:8]}"
            sample_chat_data["title"] = f"Chat {i}"
            chat_data_layer.create_chat(**sample_chat_data)
        
        # Get first 2
        result_page1 = chat_data_layer.list_chats_by_user(
            org_id=sample_chat_data["org_id"],
            user_id=sample_chat_data["user_id"],
            limit=2,
            offset=0
        )
        
        # Get next 2
        result_page2 = chat_data_layer.list_chats_by_user(
            org_id=sample_chat_data["org_id"],
            user_id=sample_chat_data["user_id"],
            limit=2,
            offset=2
        )
        
        assert len(result_page1) == 2
        assert len(result_page2) == 2
        # Verify different chats
        assert result_page1[0].session_id != result_page2[0].session_id
    
    def test_list_chats_multi_tenancy(self, chat_data_layer, sample_chat_data, clean_chats_table, test_db_conn):
        """Test multi-tenancy: only returns chats for specified user."""
        # Create chat for user 1
        user1_chat = chat_data_layer.create_chat(**sample_chat_data)
        
        # Create a second user in the database
        user2_id = str(uuid.uuid4())
        cur = test_db_conn.cursor()
        cur.execute(
            "INSERT INTO user_tb (id, org_id, name, email) VALUES (%s, %s, %s, %s)",
            (user2_id, sample_chat_data["org_id"], "User 2", f"user2-{uuid.uuid4()}@test.com")
        )
        test_db_conn.commit()
        cur.close()
        
        # Create chat for user 2 (different user, same org)
        sample_chat_data["user_id"] = user2_id
        sample_chat_data["session_id"] = str(uuid.uuid4())
        sample_chat_data["thread_id"] = f"thread_{uuid.uuid4().hex[:8]}"
        user2_chat = chat_data_layer.create_chat(**sample_chat_data)
        
        # Query for user 1
        result = chat_data_layer.list_chats_by_user(
            org_id=sample_chat_data["org_id"],
            user_id=sample_chat_data["user_id"]  # user 2
        )
        
        assert len(result) == 1
        assert result[0].session_id == user2_chat.session_id
        assert result[0].session_id != user1_chat.session_id
    
    def test_list_chats_returns_conversation_entities(self, chat_data_layer, sample_chat_data, clean_chats_table, test_db_conn):
        """Test list returns Conversation entities (not Chat)."""
        chat_data_layer.create_chat(**sample_chat_data)
        
        result = chat_data_layer.list_chats_by_user(
            org_id=sample_chat_data["org_id"],
            user_id=sample_chat_data["user_id"]
        )
        
        assert len(result) > 0
        assert isinstance(result[0], Conversation)


@pytest.mark.slow
class TestGetLatestChat:
    """Test ChatDataLayer.get_latest_chat() method."""
    
    def test_get_latest_chat_none(self, chat_data_layer, sample_chat_data, clean_chats_table, test_db_conn):
        """Test getting latest chat when none exist returns None."""
        result = chat_data_layer.get_latest_chat(
            org_id=sample_chat_data["org_id"],
            user_id=sample_chat_data["user_id"]
        )
        
        assert result is None
    
    def test_get_latest_chat_single(self, chat_data_layer, sample_chat_data, clean_chats_table, test_db_conn):
        """Test getting latest chat when only one exists."""
        created_chat = chat_data_layer.create_chat(**sample_chat_data)
        
        result = chat_data_layer.get_latest_chat(
            org_id=sample_chat_data["org_id"],
            user_id=sample_chat_data["user_id"]
        )
        
        assert result is not None
        assert result.session_id == created_chat.session_id
    
    def test_get_latest_chat_multiple(self, chat_data_layer, sample_chat_data, clean_chats_table, test_db_conn):
        """Test getting latest chat returns most recent."""
        # Create 3 chats
        chat1 = chat_data_layer.create_chat(**sample_chat_data)
        
        sample_chat_data["session_id"] = str(uuid.uuid4())
        sample_chat_data["thread_id"] = f"thread_{uuid.uuid4().hex[:8]}"
        chat2 = chat_data_layer.create_chat(**sample_chat_data)
        
        sample_chat_data["session_id"] = str(uuid.uuid4())
        sample_chat_data["thread_id"] = f"thread_{uuid.uuid4().hex[:8]}"
        chat3 = chat_data_layer.create_chat(**sample_chat_data)
        
        result = chat_data_layer.get_latest_chat(
            org_id=sample_chat_data["org_id"],
            user_id=sample_chat_data["user_id"]
        )
        
        assert result is not None
        assert result.session_id == chat3.session_id
    
    def test_get_latest_chat_multi_tenancy(self, chat_data_layer, sample_chat_data, clean_chats_table, test_db_conn):
        """Test multi-tenancy: only considers chats for specified user."""
        # Create chat for user 1
        user1_id = sample_chat_data["user_id"]
        chat_data_layer.create_chat(**sample_chat_data)
        
        # Create a second user in the database
        user2_id = str(uuid.uuid4())
        cur = test_db_conn.cursor()
        cur.execute(
            "INSERT INTO user_tb (id, org_id, name, email) VALUES (%s, %s, %s, %s)",
            (user2_id, sample_chat_data["org_id"], "User 2", f"user2-{uuid.uuid4()}@test.com")
        )
        test_db_conn.commit()
        cur.close()
        
        # Create newer chat for user 2
        sample_chat_data["user_id"] = user2_id
        sample_chat_data["session_id"] = str(uuid.uuid4())
        sample_chat_data["thread_id"] = f"thread_{uuid.uuid4().hex[:8]}"
        user2_chat = chat_data_layer.create_chat(**sample_chat_data)
        
        # Query for user 2 should return user 2's chat
        result = chat_data_layer.get_latest_chat(
            org_id=sample_chat_data["org_id"],
            user_id=sample_chat_data["user_id"]
        )
        
        assert result.session_id == user2_chat.session_id


@pytest.mark.slow
class TestGetThreadId:
    """Test ChatDataLayer.get_thread_id() method."""
    
    def test_get_thread_id_exists(self, chat_data_layer, sample_chat_data, clean_chats_table, test_db_conn):
        """Test retrieving thread_id for existing session."""
        created_chat = chat_data_layer.create_chat(**sample_chat_data)
        
        thread_id = chat_data_layer.get_thread_id(
            session_id=created_chat.session_id,
            org_id=sample_chat_data["org_id"],
            user_id=sample_chat_data["user_id"]
        )
        
        assert thread_id == created_chat.thread_id
        assert isinstance(thread_id, str)
    
    def test_get_thread_id_not_exists(self, chat_data_layer, sample_chat_data, clean_chats_table, test_db_conn):
        """Test retrieving thread_id for non-existent session raises ChatNotFoundError."""
        non_existent_session = str(uuid.uuid4())
        
        with pytest.raises(ChatNotFoundError):
            chat_data_layer.get_thread_id(
                session_id=non_existent_session,
                org_id=sample_chat_data["org_id"],
                user_id=sample_chat_data["user_id"]
            )
    
    def test_get_thread_id_invalid_session_format(self, chat_data_layer, sample_chat_data, clean_chats_table, test_db_conn):
        """Test invalid session_id format raises InvalidChatDataError."""
        with pytest.raises(InvalidChatDataError):
            chat_data_layer.get_thread_id(
                session_id="not-a-valid-uuid",
                org_id=sample_chat_data["org_id"],
                user_id=sample_chat_data["user_id"]
            )
    
    def test_get_thread_id_multi_tenancy(self, chat_data_layer, sample_chat_data, clean_chats_table, test_db_conn):
        """Test multi-tenancy: wrong user cannot get thread_id."""
        created_chat = chat_data_layer.create_chat(**sample_chat_data)
        wrong_user_id = str(uuid.uuid4())
        
        with pytest.raises(ChatNotFoundError):
            chat_data_layer.get_thread_id(
                session_id=created_chat.session_id,
                org_id=sample_chat_data["org_id"],
                user_id=wrong_user_id
            )


@pytest.mark.slow
class TestUpdateChatTitle:
    """Test ChatDataLayer.update_chat_title() method."""
    
    def test_update_chat_title_success(self, chat_data_layer, sample_chat_data, clean_chats_table, test_db_conn):
        """Test updating chat title successfully."""
        created_chat = chat_data_layer.create_chat(**sample_chat_data)
        new_title = "Updated Title"
        
        result = chat_data_layer.update_chat_title(created_chat.id, new_title)
        
        assert result is True
        
        # Verify in database
        updated_chat = chat_data_layer.get_chat_by_id(created_chat.id)
        assert updated_chat.title == new_title
    
    def test_update_chat_title_not_exists(self, chat_data_layer, clean_chats_table, test_db_conn):
        """Test updating non-existent chat returns False."""
        non_existent_id = str(uuid.uuid4())
        
        result = chat_data_layer.update_chat_title(non_existent_id, "New Title")
        
        assert result is False
    
    def test_update_chat_title_updates_timestamp(self, chat_data_layer, sample_chat_data, clean_chats_table, test_db_conn):
        """Test updating title updates updated_at timestamp."""
        created_chat = chat_data_layer.create_chat(**sample_chat_data)
        original_updated_at = created_chat.updated_at
        
        # Small delay to ensure timestamp difference
        import time
        time.sleep(0.1)
        
        chat_data_layer.update_chat_title(created_chat.id, "New Title")
        
        updated_chat = chat_data_layer.get_chat_by_id(created_chat.id)
        assert updated_chat.updated_at > original_updated_at


@pytest.mark.slow
class TestUpdateWorkingContext:
    """Test ChatDataLayer.update_working_context() method."""
    
    def test_update_working_context_success(self, chat_data_layer, sample_chat_data, clean_chats_table, test_db_conn):
        """Test updating working_context successfully."""
        created_chat = chat_data_layer.create_chat(**sample_chat_data)
        new_context = {"mode": "production", "status": "active"}
        
        result = chat_data_layer.update_working_context(created_chat.id, new_context)
        
        assert result is True
        
        # Verify in database
        updated_chat = chat_data_layer.get_chat_by_id(created_chat.id)
        assert updated_chat.working_context == new_context
    
    def test_update_working_context_not_exists(self, chat_data_layer, clean_chats_table, test_db_conn):
        """Test updating non-existent chat returns False."""
        non_existent_id = str(uuid.uuid4())
        
        result = chat_data_layer.update_working_context(non_existent_id, {"key": "value"})
        
        assert result is False
    
    def test_update_working_context_complex_data(self, chat_data_layer, sample_chat_data, clean_chats_table, test_db_conn):
        """Test updating with complex nested JSONB data."""
        created_chat = chat_data_layer.create_chat(**sample_chat_data)
        complex_context = {
            "strategy": {
                "name": "SMA Crossover",
                "params": {"fast": 10, "slow": 20}
            },
            "signals": ["buy", "sell"],
            "metadata": {
                "version": "1.0",
                "author": "test"
            }
        }
        
        chat_data_layer.update_working_context(created_chat.id, complex_context)
        
        updated_chat = chat_data_layer.get_chat_by_id(created_chat.id)
        assert updated_chat.working_context == complex_context
    
    def test_update_working_context_updates_timestamp(self, chat_data_layer, sample_chat_data, clean_chats_table, test_db_conn):
        """Test updating working_context updates updated_at timestamp."""
        created_chat = chat_data_layer.create_chat(**sample_chat_data)
        original_updated_at = created_chat.updated_at
        
        # Small delay to ensure timestamp difference
        import time
        time.sleep(0.1)
        
        chat_data_layer.update_working_context(created_chat.id, {"updated": True})
        
        updated_chat = chat_data_layer.get_chat_by_id(created_chat.id)
        assert updated_chat.updated_at > original_updated_at


@pytest.mark.slow
class TestDeleteChat:
    """Test ChatDataLayer.delete_chat() method."""
    
    def test_delete_chat_success(self, chat_data_layer, sample_chat_data, clean_chats_table, test_db_conn):
        """Test successful chat deletion."""
        created_chat = chat_data_layer.create_chat(**sample_chat_data)
        
        # Delete the chat
        deleted = chat_data_layer.delete_chat(
            chat_id=created_chat.id,
            org_id=sample_chat_data["org_id"],
            user_id=sample_chat_data["user_id"]
        )
        
        assert deleted is True
        
        # Verify chat is deleted
        retrieved_chat = chat_data_layer.get_chat_by_id(created_chat.id)
        assert retrieved_chat is None
    
    def test_delete_chat_not_exists(self, chat_data_layer, sample_chat_data, clean_chats_table, test_db_conn):
        """Test deleting non-existent chat returns False."""
        non_existent_id = str(uuid.uuid4())
        
        deleted = chat_data_layer.delete_chat(
            chat_id=non_existent_id,
            org_id=sample_chat_data["org_id"],
            user_id=sample_chat_data["user_id"]
        )
        
        assert deleted is False
    
    def test_delete_chat_wrong_org(self, chat_data_layer, sample_chat_data, clean_chats_table, test_db_conn):
        """Test multi-tenancy: cannot delete chat from different org."""
        created_chat = chat_data_layer.create_chat(**sample_chat_data)
        
        # Try to delete with wrong org_id
        deleted = chat_data_layer.delete_chat(
            chat_id=created_chat.id,
            org_id=str(uuid.uuid4()),
            user_id=sample_chat_data["user_id"]
        )
        
        assert deleted is False
        
        # Verify chat still exists
        retrieved_chat = chat_data_layer.get_chat_by_id(created_chat.id)
        assert retrieved_chat is not None
    
    def test_delete_chat_wrong_user(self, chat_data_layer, sample_chat_data, clean_chats_table, test_db_conn):
        """Test multi-tenancy: cannot delete chat from different user."""
        created_chat = chat_data_layer.create_chat(**sample_chat_data)
        
        # Try to delete with wrong user_id
        deleted = chat_data_layer.delete_chat(
            chat_id=created_chat.id,
            org_id=sample_chat_data["org_id"],
            user_id=str(uuid.uuid4())
        )
        
        assert deleted is False
        
        # Verify chat still exists
        retrieved_chat = chat_data_layer.get_chat_by_id(created_chat.id)
        assert retrieved_chat is not None

