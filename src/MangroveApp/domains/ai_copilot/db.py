"""
AI Copilot Data Layer Module

This module encapsulates all database operations for AI Copilot domain (chats/conversations).
It provides a clean separation between business logic (services.py) and data access (db.py).

Architecture:
  - Entity Models: Chat, Conversation (domain objects)
  - BaseDataLayer: Abstract base class defining data access interface
  - ChatDataLayer: Concrete implementation for Chat CRUD operations
  
Usage:
  from domains.ai_copilot.db import ChatDataLayer
  
  chat_layer = ChatDataLayer()
  chat = chat_layer.create_chat(org_id, user_id, provider, session_id, thread_id, title)
  chats = chat_layer.list_chats_by_user(org_id, user_id)
  thread_id = chat_layer.get_thread_id(session_id, org_id, user_id)

Benefits:
  - Services.py has NO SQL - only business logic
  - All database code centralized in db.py
  - Easy to test services with mocked data layer
  - Easy to change database implementation without affecting services
  - Clear data access interface
"""

import uuid
import json
from datetime import datetime
from typing import Optional, List, Dict, Any
from abc import ABC, abstractmethod

from MangroveApp.utils.utils import Utils
from MangroveApp.utils.structured_logger import get_structured_logger
from MangroveApp.utils.db_exceptions import map_psycopg2_exception
from MangroveApp.utils.db_transaction import DatabaseTransaction
from MangroveApp.domains.ai_copilot.exceptions import InvalidChatDataError, ChatNotFoundError

logger = get_structured_logger(__name__)


# ============================================================================
# ENTITY MODELS - Domain objects (not database tuples)
# ============================================================================

class Chat:
    """
    Entity model for a Chat/Conversation record.
    
    Represents a single AI conversation session stored in the 'chats' table.
    Attributes map directly to database columns.
    """
    
    def __init__(
        self,
        id: str,
        org_id: str,
        user_id: str,
        provider: str,
        session_id: str,
        thread_id: str,
        title: str,
        created_at: datetime,
        updated_at: datetime,
        strategy_id: Optional[str] = None,
        s3_key: Optional[str] = None,
        working_context: Optional[Dict[str, Any]] = None,
    ):
        self.id = id
        self.org_id = org_id
        self.user_id = user_id
        self.provider = provider
        self.session_id = session_id
        self.thread_id = thread_id
        self.title = title
        self.created_at = created_at
        self.updated_at = updated_at
        self.strategy_id = strategy_id
        self.s3_key = s3_key
        self.working_context = working_context or {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert entity to dictionary for API responses."""
        return {
            "id": self.id,
            "org_id": self.org_id,
            "user_id": self.user_id,
            "provider": self.provider,
            "session_id": self.session_id,
            "thread_id": self.thread_id,
            "title": self.title,
            "created_at": self.created_at.isoformat() if isinstance(self.created_at, datetime) else self.created_at,
            "updated_at": self.updated_at.isoformat() if isinstance(self.updated_at, datetime) else self.updated_at,
            "strategy_id": self.strategy_id,
            "s3_key": self.s3_key,
            "working_context": self.working_context,
        }
    
    def validate(self) -> None:
        """
        Validate chat entity data.
        
        Raises:
            InvalidChatDataError: If validation fails
        """
        # Required fields
        if not self.org_id:
            raise InvalidChatDataError("org_id is required", field="org_id")
        if not self.user_id:
            raise InvalidChatDataError("user_id is required", field="user_id")
        if not self.provider:
            raise InvalidChatDataError("provider is required", field="provider")
        if not self.session_id:
            raise InvalidChatDataError("session_id is required", field="session_id")
        if not self.thread_id:
            raise InvalidChatDataError("thread_id is required", field="thread_id")
        if not self.title:
            raise InvalidChatDataError("title is required", field="title")
        
        # UUID format validation
        try:
            uuid.UUID(str(self.session_id))
        except (ValueError, AttributeError):
            raise InvalidChatDataError("session_id must be a valid UUID", field="session_id")
        
        # String length validation
        if len(self.title) > 500:
            raise InvalidChatDataError("title must be 500 characters or less", field="title")
        if len(self.provider) > 100:
            raise InvalidChatDataError("provider must be 100 characters or less", field="provider")
        
        # Working context must be a dict
        if self.working_context is not None and not isinstance(self.working_context, dict):
            raise InvalidChatDataError("working_context must be a dictionary", field="working_context")
    
    @staticmethod
    def from_dict(data: Dict[str, Any]) -> 'Chat':
        """Create entity from dictionary."""
        return Chat(
            id=data.get("id"),
            org_id=data.get("org_id"),
            user_id=data.get("user_id"),
            provider=data.get("provider"),
            session_id=data.get("session_id"),
            thread_id=data.get("thread_id"),
            title=data.get("title"),
            created_at=data.get("created_at"),
            updated_at=data.get("updated_at"),
            strategy_id=data.get("strategy_id"),
            s3_key=data.get("s3_key"),
            working_context=data.get("working_context", {}),
        )
    
    @staticmethod
    def from_db_row(row: tuple) -> 'Chat':
        """Create entity from database row tuple.
        
        Expected row order from SELECT:
        (id, org_id, user_id, provider, session_id, thread_id, title, 
         created_at, updated_at, strategy_id, s3_key, working_context)
        """
        return Chat(
            id=str(row[0]),
            org_id=str(row[1]),
            user_id=str(row[2]),
            provider=row[3],
            session_id=str(row[4]),
            thread_id=row[5],
            title=row[6],
            created_at=row[7],
            updated_at=row[8],
            strategy_id=str(row[9]) if row[9] else None,
            s3_key=row[10],
            working_context=row[11] or {},
        )


class Conversation:
    """
    View entity for conversation summary (list view).
    
    Lightweight version of Chat entity used in list operations.
    Only includes fields needed for conversation listing.
    """
    
    def __init__(
        self,
        session_id: str,
        thread_id: str,
        title: str,
        created_at: datetime,
        provider: str,
        org_id: str,
        user_id: str,
    ):
        self.session_id = session_id
        self.thread_id = thread_id
        self.title = title
        self.created_at = created_at
        self.provider = provider
        self.org_id = org_id
        self.user_id = user_id
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert entity to dictionary for API responses."""
        return {
            "session_id": self.session_id,
            "thread_id": self.thread_id,
            "title": self.title,
            "created_at": self.created_at.isoformat() if isinstance(self.created_at, datetime) else self.created_at,
            "provider": self.provider,
            "org_id": self.org_id,
            "user_id": self.user_id,
        }
    
    def validate(self) -> None:
        """
        Validate conversation entity data.
        
        Raises:
            InvalidChatDataError: If validation fails
        """
        # Required fields
        if not self.session_id:
            raise InvalidChatDataError("session_id is required", field="session_id")
        if not self.thread_id:
            raise InvalidChatDataError("thread_id is required", field="thread_id")
        if not self.title:
            raise InvalidChatDataError("title is required", field="title")
        if not self.org_id:
            raise InvalidChatDataError("org_id is required", field="org_id")
        if not self.user_id:
            raise InvalidChatDataError("user_id is required", field="user_id")
        if not self.provider:
            raise InvalidChatDataError("provider is required", field="provider")
        
        # UUID format validation
        try:
            uuid.UUID(str(self.session_id))
        except (ValueError, AttributeError):
            raise InvalidChatDataError("session_id must be a valid UUID", field="session_id")


# ============================================================================
# BASE DATA LAYER - Abstract interface
# ============================================================================

class BaseDataLayer(ABC):
    """
    Abstract base class defining the data access interface.
    
    All data layer implementations must inherit from this class
    and implement all abstract methods.
    """
    
    @abstractmethod
    def create_chat(
        self,
        org_id: str,
        user_id: str,
        provider: str,
        session_id: str,
        thread_id: str,
        title: str,
        working_context: Optional[Dict[str, Any]] = None,
    ) -> Chat:
        """Create a new chat record."""
        pass
    
    @abstractmethod
    def get_chat_by_id(self, chat_id: str) -> Optional[Chat]:
        """Retrieve a single chat by ID."""
        pass
    
    @abstractmethod
    def get_chat_by_session(
        self,
        session_id: str,
        org_id: str,
        user_id: str,
    ) -> Optional[Chat]:
        """Retrieve a chat by session_id (scoped to org/user)."""
        pass
    
    @abstractmethod
    def list_chats_by_user(
        self,
        org_id: str,
        user_id: str,
        limit: int = 100,
        offset: int = 0,
    ) -> List[Conversation]:
        """List all chats for a specific user (ordered by created_at DESC)."""
        pass
    
    @abstractmethod
    def get_latest_chat(self, org_id: str, user_id: str) -> Optional[Conversation]:
        """Get the most recently created chat for a user."""
        pass
    
    @abstractmethod
    def get_thread_id(
        self,
        session_id: str,
        org_id: str,
        user_id: str,
    ) -> str:
        """Retrieve thread_id for a given session_id (for OpenAI operations)."""
        pass
    
    @abstractmethod
    def update_chat_title(self, chat_id: str, new_title: str) -> bool:
        """Update the title of a chat."""
        pass
    
    @abstractmethod
    def update_working_context(
        self,
        chat_id: str,
        working_context: Dict[str, Any],
    ) -> bool:
        """Update the working_context JSONB field."""
        pass
    
    @abstractmethod
    def delete_chat(self, chat_id: str, org_id: str, user_id: str) -> bool:
        """Delete a chat (scoped to org/user for security)."""
        pass


# ============================================================================
# CHAT DATA LAYER - Concrete implementation
# ============================================================================

class ChatDataLayer(BaseDataLayer):
    """
    Data access layer for Chat operations.
    
    Encapsulates all SQL queries and database operations for chats.
    Connection management is handled internally.
    All methods work with Chat/Conversation entity models, not raw tuples.
    """
    
    def create_chat(
        self,
        org_id: str,
        user_id: str,
        provider: str,
        session_id: str,
        thread_id: str,
        title: str,
        working_context: Optional[Dict[str, Any]] = None,
    ) -> Chat:
        """
        Create a new chat record in the database.
        
        Args:
            org_id: Organization ID (UUID)
            user_id: User ID (UUID)
            provider: LLM provider name (e.g., 'openai')
            session_id: Session ID (UUID)
            thread_id: OpenAI thread ID (string)
            title: Chat title
            working_context: Optional JSONB context data
        
        Returns:
            Chat entity with generated ID and timestamps
        
        Raises:
            InvalidChatDataError: If validation fails
            Exception: If database operation fails
        """
        if working_context is None:
            working_context = {}
        
        # Validate input data before database operation
        temp_chat = Chat(
            id="validation",
            org_id=org_id,
            user_id=user_id,
            provider=provider,
            session_id=str(session_id),
            thread_id=thread_id,
            title=title,
            created_at=datetime.now(),
            updated_at=datetime.now(),
            working_context=working_context,
        )
        temp_chat.validate()
        
        conn = Utils.db_connect()
        try:
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO chats 
                (org_id, user_id, provider, session_id, thread_id, title, working_context)
                VALUES (%s, %s, %s, %s::uuid, %s, %s, %s)
                RETURNING id, created_at, updated_at
                """,
                (org_id, user_id, provider, str(session_id), thread_id, title, json.dumps(working_context)),
            )
            result = cur.fetchone()
            if not result:
                raise Exception("Failed to create chat: no result returned")
            
            chat_id, created_at, updated_at = result
            conn.commit()
            
            logger.info(f"Chat created: session_id={session_id}, chat_id={chat_id}")
            
            return Chat(
                id=str(chat_id),
                org_id=org_id,
                user_id=user_id,
                provider=provider,
                session_id=str(session_id),
                thread_id=thread_id,
                title=title,
                created_at=created_at,
                updated_at=updated_at,
                working_context=working_context,
            )
        except Exception as e:
            conn.rollback()
            logger.error(f"Error creating chat: {e}")
            # Map psycopg2 exceptions to database exceptions
            if hasattr(e, '__module__') and 'psycopg2' in e.__module__:
                raise map_psycopg2_exception(e, "creating chat")
            raise
        finally:
            cur.close()
            conn.close()
    
    def get_chat_by_id(self, chat_id: str) -> Optional[Chat]:
        """
        Retrieve a single chat by its ID.
        
        Args:
            chat_id: Chat ID (UUID)
        
        Returns:
            Chat entity if found, None otherwise
        """
        conn = Utils.db_connect()
        try:
            cur = conn.cursor()
            cur.execute(
                """
                SELECT id, org_id, user_id, provider, session_id, thread_id, title,
                       created_at, updated_at, strategy_id, s3_key, working_context
                FROM chats
                WHERE id = %s::uuid
                """,
                (chat_id,),
            )
            row = cur.fetchone()
            return Chat.from_db_row(row) if row else None
        finally:
            cur.close()
            conn.close()
    
    def get_chat_by_session(
        self,
        session_id: str,
        org_id: str,
        user_id: str,
    ) -> Optional[Chat]:
        """
        Retrieve a chat by session_id (scoped to org/user for security).
        
        Args:
            session_id: Session ID (UUID)
            org_id: Organization ID for scoping
            user_id: User ID for scoping
        
        Returns:
            Chat entity if found, None otherwise
        """
        conn = Utils.db_connect()
        try:
            cur = conn.cursor()
            cur.execute(
                """
                SELECT id, org_id, user_id, provider, session_id, thread_id, title,
                       created_at, updated_at, strategy_id, s3_key, working_context
                FROM chats
                WHERE session_id = %s::uuid AND org_id = %s AND user_id = %s
                """,
                (str(session_id), org_id, user_id),
            )
            row = cur.fetchone()
            return Chat.from_db_row(row) if row else None
        finally:
            cur.close()
            conn.close()
    
    def list_chats_by_user(
        self,
        org_id: str,
        user_id: str,
        limit: int = 100,
        offset: int = 0,
    ) -> List[Conversation]:
        """
        List all chats for a specific user, ordered by creation date (newest first).
        
        Args:
            org_id: Organization ID
            user_id: User ID
            limit: Maximum number of results (default 100)
            offset: Pagination offset (default 0)
        
        Returns:
            List of Conversation entities (lightweight view)
        """
        conn = Utils.db_connect()
        try:
            cur = conn.cursor()
            cur.execute(
                """
                SELECT session_id::text, thread_id, title, created_at, provider
                FROM chats
                WHERE org_id = %s AND user_id = %s
                ORDER BY created_at DESC
                LIMIT %s OFFSET %s
                """,
                (org_id, user_id, limit, offset),
            )
            rows = cur.fetchall()
            return [
                Conversation(
                    session_id=row[0],
                    thread_id=row[1],
                    title=row[2],
                    created_at=row[3],
                    provider=row[4],
                    org_id=org_id,
                    user_id=user_id,
                )
                for row in rows
            ]
        finally:
            cur.close()
            conn.close()
    
    def get_latest_chat(self, org_id: str, user_id: str) -> Optional[Conversation]:
        """
        Get the most recently created chat for a user.
        
        Args:
            org_id: Organization ID
            user_id: User ID
        
        Returns:
            Most recent Conversation entity, or None if no chats exist
        """
        conn = Utils.db_connect()
        try:
            cur = conn.cursor()
            cur.execute(
                """
                SELECT session_id::text, thread_id, title, created_at, provider
                FROM chats
                WHERE org_id = %s AND user_id = %s
                ORDER BY created_at DESC
                LIMIT 1
                """,
                (org_id, user_id),
            )
            row = cur.fetchone()
            if not row:
                return None
            
            return Conversation(
                session_id=row[0],
                thread_id=row[1],
                title=row[2],
                created_at=row[3],
                provider=row[4],
                org_id=org_id,
                user_id=user_id,
            )
        finally:
            cur.close()
            conn.close()
    
    def get_thread_id(
        self,
        session_id: str,
        org_id: str,
        user_id: str,
    ) -> str:
        """
        Retrieve the OpenAI thread_id for a given session_id.
        
        This is used by services to interact with OpenAI API.
        Scoped to org/user for security.
        
        Args:
            session_id: Session ID (UUID)
            org_id: Organization ID
            user_id: User ID
        
        Returns:
            OpenAI thread ID (string)
        
        Raises:
            InvalidChatDataError: If session_id format is invalid
            ChatNotFoundError: If session not found
        """
        try:
            session_uuid = uuid.UUID(session_id)
        except ValueError as exc:
            logger.error(f"Invalid session_id format: {session_id}")
            raise InvalidChatDataError("session_id must be a valid UUID", field="session_id") from exc
        
        conn = Utils.db_connect()
        try:
            cur = conn.cursor()
            cur.execute(
                """
                SELECT thread_id
                FROM chats
                WHERE session_id = %s AND org_id = %s AND user_id = %s
                """,
                (str(session_uuid), org_id, user_id),
            )
            result = cur.fetchone()
            if not result:
                logger.warning(f"Chat not found: session_id={session_id}, org_id={org_id}, user_id={user_id}")
                raise ChatNotFoundError(session_id)
            
            return result[0]
        finally:
            cur.close()
            conn.close()
    
    def update_chat_title(self, chat_id: str, new_title: str) -> bool:
        """
        Update the title of a chat.
        
        Args:
            chat_id: Chat ID (UUID)
            new_title: New title value
        
        Returns:
            True if update successful, False if chat not found
        """
        conn = Utils.db_connect()
        try:
            cur = conn.cursor()
            cur.execute(
                """
                UPDATE chats
                SET title = %s, updated_at = now()
                WHERE id = %s::uuid
                """,
                (new_title, chat_id),
            )
            updated = cur.rowcount > 0
            conn.commit()
            
            if updated:
                logger.info(f"Chat title updated: chat_id={chat_id}, new_title={new_title}")
            
            return updated
        except Exception as e:
            conn.rollback()
            logger.error(f"Error updating chat title: {e}")
            # Map psycopg2 exceptions to database exceptions
            if hasattr(e, '__module__') and 'psycopg2' in e.__module__:
                raise map_psycopg2_exception(e, "updating chat title")
            raise
        finally:
            cur.close()
            conn.close()
    
    def update_working_context(
        self,
        chat_id: str,
        working_context: Dict[str, Any],
    ) -> bool:
        """
        Update the working_context JSONB field.
        
        Args:
            chat_id: Chat ID (UUID)
            working_context: JSONB context data
        
        Returns:
            True if update successful, False if chat not found
        """
        conn = Utils.db_connect()
        try:
            cur = conn.cursor()
            cur.execute(
                """
                UPDATE chats
                SET working_context = %s, updated_at = now()
                WHERE id = %s::uuid
                """,
                (json.dumps(working_context), chat_id),
            )
            updated = cur.rowcount > 0
            conn.commit()
            
            if updated:
                logger.info(f"Chat working_context updated: chat_id={chat_id}")
            
            return updated
        except Exception as e:
            conn.rollback()
            logger.error(f"Error updating working context: {e}")
            # Map psycopg2 exceptions to database exceptions
            if hasattr(e, '__module__') and 'psycopg2' in e.__module__:
                raise map_psycopg2_exception(e, "updating working context")
            raise
        finally:
            cur.close()
            conn.close()
    
    def delete_chat(self, chat_id: str, org_id: str, user_id: str) -> bool:
        """
        Delete a chat record from the database.
        
        Uses a transaction to ensure atomic deletion. Scoped to org_id and user_id
        for security (users can only delete their own chats).
        
        Args:
            chat_id: Chat ID (UUID)
            org_id: Organization ID for scoping
            user_id: User ID for scoping
        
        Returns:
            True if chat was deleted, False if not found
        
        Raises:
            Exception: If database operation fails
        
        Example:
            deleted = chat_layer.delete_chat(chat_id, org_id, user_id)
            if deleted:
                print("Chat deleted successfully")
        """
        with DatabaseTransaction() as conn:
            try:
                cur = conn.cursor()
                cur.execute(
                    """
                    DELETE FROM chats
                    WHERE id = %s::uuid AND org_id = %s AND user_id = %s
                    """,
                    (chat_id, org_id, user_id),
                )
                deleted = cur.rowcount > 0
                
                if deleted:
                    logger.info(f"Chat deleted: chat_id={chat_id}, org_id={org_id}, user_id={user_id}")
                else:
                    logger.warning(f"Chat not found for deletion: chat_id={chat_id}")
                
                return deleted
            except Exception as e:
                logger.error(f"Error deleting chat: {e}")
                # Map psycopg2 exceptions to database exceptions
                if hasattr(e, '__module__') and 'psycopg2' in e.__module__:
                    raise map_psycopg2_exception(e, "deleting chat")
                raise
            finally:
                cur.close()
                # Connection close is handled by DatabaseTransaction
