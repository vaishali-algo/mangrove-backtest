"""
Test data generation utilities.

Provides functions for generating common test data such as:
- UUIDs
- Session IDs
- Timestamps
- OpenAI thread IDs
- Test organization and user data
"""

import uuid
from datetime import datetime, timezone
from typing import Dict, Any


def generate_uuid() -> str:
    """
    Generate a UUID string.
    
    Returns:
        str: A UUID string in standard format
    """
    return str(uuid.uuid4())


def generate_session_id() -> str:
    """
    Generate a session ID (UUID format).
    
    Returns:
        str: A UUID string suitable for use as a session ID
    """
    return generate_uuid()


def generate_timestamp() -> str:
    """
    Generate an ISO format timestamp.
    
    Returns:
        str: ISO format timestamp string with timezone
    """
    return datetime.now(timezone.utc).isoformat()


def generate_thread_id() -> str:
    """
    Generate an OpenAI thread ID.
    
    OpenAI thread IDs typically have a "thread_" prefix followed by alphanumeric characters.
    This generates a realistic-looking thread ID.
    
    Returns:
        str: A thread ID string with "thread_" prefix
    """
    # OpenAI thread IDs are typically like "thread_abc123xyz"
    # We'll use a shortened UUID to make it look realistic
    short_id = str(uuid.uuid4()).replace("-", "")[:16]
    return f"thread_{short_id}"


def generate_test_org(org_id: str = None, name: str = None) -> Dict[str, Any]:
    """
    Generate test organization data.
    
    Args:
        org_id: Optional organization ID (UUID). If not provided, generates a new one.
        name: Optional organization name. If not provided, uses a default.
    
    Returns:
        dict: Dictionary containing organization test data
    """
    return {
        "id": org_id or generate_uuid(),
        "name": name or "Test Organization",
        "ria_flag": False,
    }


def generate_test_user(user_id: str = None, org_id: str = None, name: str = None, email: str = None) -> Dict[str, Any]:
    """
    Generate test user data.
    
    Args:
        user_id: Optional user ID (UUID). If not provided, generates a new one.
        org_id: Optional organization ID (UUID). If not provided, generates a new one.
        name: Optional user name. If not provided, uses a default.
        email: Optional user email. If not provided, generates a default email.
    
    Returns:
        dict: Dictionary containing user test data
    """
    if email is None:
        email = f"test.user.{generate_uuid()[:8]}@test.local"
    
    return {
        "id": user_id or generate_uuid(),
        "org_id": org_id or generate_uuid(),
        "name": name or "Test User",
        "email": email,
    }

