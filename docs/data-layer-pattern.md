# Data Layer Pattern Architecture

## Overview

The Data Layer Pattern (also called Data Access Objects or DAO pattern) provides a clean abstraction between business logic (services) and database operations. This documentation explains the architecture implemented in `domains/ai_copilot/db.py`.

## Problem Solved

**Before Data Layer Pattern:**
```
Services (business logic)
    |
    v
SQL queries scattered throughout
    |
    v
Raw database tuples
    |
    v
Manual result parsing
```

**Issues:**
- Services depend on database implementation details
- Hard to test services without mocking database
- Code duplication (similar SQL queries in multiple places)
- Maintenance burden (SQL changes require modifying services)
- Tight coupling between business logic and data access

**After Data Layer Pattern:**
```
Services (business logic only)
    |
    v
ChatDataLayer (all database operations)
    |
    v
Chat/Conversation Entities (domain objects)
    |
    v
Database
```

**Benefits:**
- Services focus purely on business logic
- Easy to test services with mocked data layer
- All database code centralized in one place
- Easy to change database implementation
- Clean separation of concerns

---

## Architecture Components

### 1. Entity Models

Domain objects that represent database records, NOT raw tuples.

#### Chat Entity

Represents a single conversation/chat record from the `chats` table.

```python
from domains.ai_copilot.db import Chat

chat = Chat(
    id="...",
    org_id="...",
    user_id="...",
    provider="openai",
    session_id="...",
    thread_id="...",
    title="My Conversation",
    created_at=datetime.now(),
    updated_at=datetime.now(),
    working_context={"key": "value"}
)

# Convert to dictionary for API response
chat_dict = chat.to_dict()

# Create from database row
chat = Chat.from_db_row(database_row)

# Create from dictionary
chat = Chat.from_dict({"id": "...", "org_id": "...", ...})
```

#### Conversation Entity

Lightweight view entity used in list operations. Contains only fields needed for conversation listing.

```python
conversation = Conversation(
    session_id="...",
    thread_id="...",
    title="...",
    created_at=datetime.now(),
    provider="openai",
    org_id="...",
    user_id="..."
)

# Convert to dictionary for API response
conv_dict = conversation.to_dict()
```

### 2. BaseDataLayer (Abstract Interface)

Abstract base class that defines the contract all data layers must implement.

```python
from abc import ABC, abstractmethod
from domains.ai_copilot.db import BaseDataLayer, Chat, Conversation

class BaseDataLayer(ABC):
    @abstractmethod
    def create_chat(...) -> Chat:
        """Create a new chat"""
        pass
    
    @abstractmethod
    def get_chat_by_id(chat_id: str) -> Optional[Chat]:
        """Retrieve single chat"""
        pass
    
    @abstractmethod
    def list_chats_by_user(...) -> List[Conversation]:
        """List chats for user"""
        pass
    
    # ... more methods
```

**Why an abstract base class?**
- Defines the interface that all implementations must follow
- Enables testing with mock implementations
- Enables swapping implementations (PostgreSQL to MongoDB, etc.)

### 3. ChatDataLayer (Concrete Implementation)

Implements `BaseDataLayer` with actual database operations.

All SQL queries live here. Services have ZERO SQL.

---

## Usage in Services

### Before (Mixed Concerns)

```python
# domains/ai_copilot/services.py - BAD
def create_conversation() -> dict:
    """Services should NOT have SQL!"""
    thread = openai_client.create_thread()
    session_id = uuid.uuid4()
    
    conn = Utils.db_connect()  # BAD: Database in service!
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO chats (...) VALUES (...) RETURNING created_at",
        (org_id, user_id, provider, str(session_id), thread.id, title, json.dumps({}))
    )
    created_at = cur.fetchone()[0]
    conn.commit()
    cur.close()
    conn.close()
    
    return {"session_id": str(session_id), "created_at": created_at.isoformat()}
```

**Problems:**
- SQL in service layer
- Manual connection management
- Manual result parsing
- Hard to test without database

### After (Clean Separation)

```python
# domains/ai_copilot/services.py - GOOD
from domains.ai_copilot.db import ChatDataLayer

chat_layer = ChatDataLayer()

def create_conversation() -> dict:
    """Service focuses on business logic only"""
    # Business logic: create OpenAI thread
    thread = openai_client.create_thread()
    session_id = uuid.uuid4()
    
    # Data persistence: delegate to data layer
    chat = chat_layer.create_chat(
        org_id=org_id,
        user_id=user_id,
        provider=PROVIDER_ALIAS,
        session_id=session_id,
        thread_id=thread.id,
        title="New Conversation"
    )
    
    # Return entity as dictionary
    return chat.to_dict()
```

**Benefits:**
- NO SQL in service layer
- Data layer handles connections
- Automatic result parsing (returns entities)
- Easy to test with mock data layer

---

## Complete Example

### Service Layer

```python
# domains/ai_copilot/services.py

from domains.ai_copilot.db import ChatDataLayer

# Initialize data layer (single instance)
chat_layer = ChatDataLayer()

def create_conversation() -> dict:
    """Create new conversation - business logic only"""
    client = get_openai_client()
    thread = client.beta.threads.create()
    
    org_id, user_id = _get_default_tenant()
    
    # Delegate to data layer
    chat = chat_layer.create_chat(
        org_id=org_id,
        user_id=user_id,
        provider=PROVIDER_ALIAS,
        session_id=uuid.uuid4(),
        thread_id=thread.id,
        title="New Conversation"
    )
    
    return chat.to_dict()


def list_conversations() -> list:
    """List all conversations - business logic only"""
    org_id, user_id = _get_default_tenant()
    
    # Data layer handles all SQL and parsing
    conversations = chat_layer.list_chats_by_user(
        org_id=org_id,
        user_id=user_id
    )
    
    # Convert entities to dictionaries
    return [conv.to_dict() for conv in conversations]


def get_conversation_thread_id(session_id: str) -> str:
    """Get thread ID - needed for OpenAI operations"""
    org_id, user_id = _get_default_tenant()
    
    # Data layer handles validation and lookup
    return chat_layer.get_thread_id(
        session_id=session_id,
        org_id=org_id,
        user_id=user_id
    )
```

### Data Layer

```python
# domains/ai_copilot/db.py

class ChatDataLayer(BaseDataLayer):
    
    def create_chat(self, org_id, user_id, provider, session_id, thread_id, title, 
                   working_context=None):
        """All SQL lives here"""
        conn = Utils.db_connect()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO chats (...) VALUES (...) RETURNING id, created_at, updated_at",
            (org_id, user_id, provider, str(session_id), thread_id, title, 
             json.dumps(working_context or {}))
        )
        chat_id, created_at, updated_at = cur.fetchone()
        conn.commit()
        cur.close()
        conn.close()
        
        # Return entity, not raw tuple
        return Chat(
            id=str(chat_id),
            org_id=org_id,
            user_id=user_id,
            provider=provider,
            session_id=str(session_id),
            thread_id=thread_id,
            title=title,
            created_at=created_at,
            updated_at=updated_at
        )
    
    def list_chats_by_user(self, org_id, user_id, limit=100, offset=0):
        """All SQL lives here"""
        conn = Utils.db_connect()
        cur = conn.cursor()
        cur.execute(
            "SELECT session_id::text, thread_id, title, created_at, provider "
            "FROM chats WHERE org_id = %s AND user_id = %s "
            "ORDER BY created_at DESC LIMIT %s OFFSET %s",
            (org_id, user_id, limit, offset)
        )
        rows = cur.fetchall()
        cur.close()
        conn.close()
        
        # Convert rows to entities
        return [
            Conversation(
                session_id=row[0],
                thread_id=row[1],
                title=row[2],
                created_at=row[3],
                provider=row[4],
                org_id=org_id,
                user_id=user_id
            )
            for row in rows
        ]
```

---

## Testing Strategy

### Testing Services (No Database Needed!)

```python
# tests/unit/test_services.py

from unittest.mock import Mock, patch
from domains.ai_copilot import services
from domains.ai_copilot.db import Chat, Conversation

def test_create_conversation():
    """Test service business logic with mocked data layer"""
    
    # Mock the data layer
    mock_chat_layer = Mock()
    mock_chat = Chat(
        id="chat-123",
        org_id="org-123",
        user_id="user-123",
        provider="openai",
        session_id="session-123",
        thread_id="thread-456",
        title="New Conversation",
        created_at=datetime.now(),
        updated_at=datetime.now()
    )
    mock_chat_layer.create_chat.return_value = mock_chat
    
    # Patch the data layer in services
    with patch.object(services, 'chat_layer', mock_chat_layer):
        result = services.create_conversation()
    
    # Assert service logic
    assert result['session_id'] == 'session-123'
    assert result['title'] == 'New Conversation'
    
    # Verify data layer was called correctly
    mock_chat_layer.create_chat.assert_called_once()
```

### Testing Data Layer (With Test Database)

```python
# tests/unit/test_db.py

from domains.ai_copilot.db import ChatDataLayer

def test_create_chat(test_db):
    """Test data layer with actual database"""
    chat_layer = ChatDataLayer()
    
    chat = chat_layer.create_chat(
        org_id="org-123",
        user_id="user-123",
        provider="openai",
        session_id="session-123",
        thread_id="thread-456",
        title="Test Chat"
    )
    
    assert chat.id is not None
    assert chat.session_id == "session-123"
    
    # Verify in database
    retrieved = chat_layer.get_chat_by_session(
        session_id="session-123",
        org_id="org-123",
        user_id="user-123"
    )
    assert retrieved.id == chat.id
```

---

## Design Patterns Used

### 1. Data Access Object (DAO) Pattern
Encapsulates database operations in a dedicated object.

### 2. Entity Pattern
Domain objects that represent database records (not raw tuples).

### 3. Abstract Base Class Pattern
Defines interface with `BaseDataLayer`, enables testing and substitution.

### 4. Factory Pattern
`Chat.from_db_row()` and `from_dict()` for creating entities.

---

## Adding New Operations

### Step 1: Add Method to BaseDataLayer

```python
class BaseDataLayer(ABC):
    @abstractmethod
    def delete_chat(self, chat_id: str) -> bool:
        """Delete a chat"""
        pass
```

### Step 2: Implement in ChatDataLayer

```python
class ChatDataLayer(BaseDataLayer):
    def delete_chat(self, chat_id: str) -> bool:
        """Delete a chat"""
        conn = Utils.db_connect()
        try:
            cur = conn.cursor()
            cur.execute(
                "DELETE FROM chats WHERE id = %s::uuid",
                (chat_id,)
            )
            deleted = cur.rowcount > 0
            conn.commit()
            return deleted
        finally:
            cur.close()
            conn.close()
```

### Step 3: Use in Service

```python
def delete_conversation(session_id: str) -> bool:
    org_id, user_id = _get_default_tenant()
    chat = chat_layer.get_chat_by_session(session_id, org_id, user_id)
    if not chat:
        raise ValueError("Conversation not found")
    return chat_layer.delete_chat(chat.id)
```

---

## Current Status

**Stories 2.1-2.4: Data Layer Pattern Implementation** COMPLETE

**Deliverables:**
- `Chat` and `Conversation` entity models (Story 2.1)
- `BaseDataLayer` abstract interface (Story 2.1)
- `ChatDataLayer` concrete implementation with CRUD methods (Story 2.2)
- Entity models with to_dict/from_dict methods (Story 2.3)
- Services refactored to use data layer - zero SQL in services.py (Story 2.4)
- Comprehensive documentation (this file)
- All 63 tests passing (local and Docker)
- Clear separation: Services (business logic) <-> Data Layer (database operations)

**Next Steps:**
- Story 2.5: Implement transaction management
- Story 2.6: Create shared database utilities
- Story 2.7: Add entity validation and error handling
- Story 2.8: Unit tests for data access layer

---

## Quick Reference

```python
# Import data layer
from domains.ai_copilot.db import ChatDataLayer, Chat, Conversation

# Initialize (should be done once at module level)
chat_layer = ChatDataLayer()

# CREATE
chat = chat_layer.create_chat(org_id, user_id, provider, session_id, thread_id, title)

# READ single
chat = chat_layer.get_chat_by_id(chat_id)
chat = chat_layer.get_chat_by_session(session_id, org_id, user_id)

# READ list
conversations = chat_layer.list_chats_by_user(org_id, user_id)

# READ specific field
thread_id = chat_layer.get_thread_id(session_id, org_id, user_id)

# UPDATE
chat_layer.update_chat_title(chat_id, new_title)
chat_layer.update_working_context(chat_id, context_dict)

# Entity to dict
chat_dict = chat.to_dict()

# Entity creation
chat = Chat.from_db_row(database_tuple)
chat = Chat.from_dict(dictionary)
```

---

## Files

- `src/MangroveApp/domains/ai_copilot/db.py` - Data layer implementation
- `docs/data-layer-pattern.md` - This documentation
