"""
API response validation utilities.

Provides functions for validating API response structures and content.
"""

from typing import Dict, Any, List, Optional
import json


def assert_response_status(response, expected_status: int):
    """
    Assert that a response has the expected HTTP status code.
    
    Args:
        response: Flask test client response or requests Response object
        expected_status: Expected HTTP status code (e.g., 200, 201, 404)
    
    Raises:
        AssertionError: If the response status code doesn't match expected
    """
    actual_status = getattr(response, "status_code", None)
    if actual_status is None:
        raise AssertionError(f"Response object does not have status_code attribute")
    
    assert actual_status == expected_status, (
        f"Expected status {expected_status}, got {actual_status}. "
        f"Response: {getattr(response, 'data', 'N/A')}"
    )


def validate_api_response_structure(response_data: Dict[str, Any], expected_keys: List[str], require_all: bool = True):
    """
    Validate that a response dictionary contains expected keys.
    
    Args:
        response_data: Response data dictionary
        expected_keys: List of keys that should be present
        require_all: If True, all keys must be present. If False, at least one must be present.
    
    Raises:
        AssertionError: If the response structure doesn't match expectations
    """
    if not isinstance(response_data, dict):
        raise AssertionError(f"Response data is not a dictionary: {type(response_data)}")
    
    missing_keys = [key for key in expected_keys if key not in response_data]
    
    if require_all and missing_keys:
        raise AssertionError(
            f"Response missing required keys: {missing_keys}. "
            f"Found keys: {list(response_data.keys())}"
        )
    elif not require_all and len(missing_keys) == len(expected_keys):
        raise AssertionError(
            f"Response missing all expected keys. "
            f"Expected at least one of: {expected_keys}, "
            f"Found keys: {list(response_data.keys())}"
        )


def validate_health_response(response_data: Dict[str, Any]):
    """
    Validate health endpoint response structure.
    
    Expected structure:
    {
        "status": "healthy" | "unhealthy",
        "service": str,
        "version": str,
        "checks": {
            "database": {"status": str, "error": str | null},
            "openai": {"status": str, "error": str | null}
        }
    }
    
    Args:
        response_data: Response data dictionary from health endpoint
    
    Raises:
        AssertionError: If the response structure doesn't match expected format
    """
    validate_api_response_structure(
        response_data,
        ["status", "service", "version", "checks"],
        require_all=True
    )
    
    assert response_data["status"] in ["healthy", "unhealthy"], (
        f"Invalid status value: {response_data['status']}"
    )
    
    assert isinstance(response_data["checks"], dict), (
        "checks must be a dictionary"
    )
    
    assert "database" in response_data["checks"], (
        "checks must contain 'database' key"
    )
    
    assert "openai" in response_data["checks"], (
        "checks must contain 'openai' key"
    )
    
    for check_name, check_data in response_data["checks"].items():
        assert isinstance(check_data, dict), (
            f"Check '{check_name}' must be a dictionary"
        )
        assert "status" in check_data, (
            f"Check '{check_name}' must have 'status' key"
        )
        assert check_data["status"] in ["healthy", "unhealthy"], (
            f"Invalid check status for '{check_name}': {check_data['status']}"
        )


def validate_conversation_response(response_data: Dict[str, Any], require_conversation: bool = True):
    """
    Validate conversation endpoint response structure.
    
    Expected structure:
    {
        "success": bool,
        "conversation": {
            "session_id": str (UUID),
            "openai_thread_id": str,
            "created_at": str (ISO timestamp),
            "title": str,
            "org_id": str (UUID),
            "user_id": str (UUID),
            "provider": str
        },
        "error": str | null
    }
    
    Args:
        response_data: Response data dictionary from conversation endpoint
        require_conversation: If True, requires conversation object. If False, allows error responses.
    
    Raises:
        AssertionError: If the response structure doesn't match expected format
    """
    validate_api_response_structure(
        response_data,
        ["success"],
        require_all=True
    )
    
    assert isinstance(response_data["success"], bool), (
        "success must be a boolean"
    )
    
    if response_data["success"]:
        if require_conversation:
            assert "conversation" in response_data, (
                "Successful response must contain 'conversation' key"
            )
            
            conversation = response_data["conversation"]
            validate_api_response_structure(
                conversation,
                ["session_id", "openai_thread_id", "created_at", "title", "org_id", "user_id", "provider"],
                require_all=True
            )
            
            assert conversation["provider"] == "openai", (
                f"Expected provider 'openai', got '{conversation['provider']}'"
            )
    else:
        assert "error" in response_data, (
            "Unsuccessful response must contain 'error' key"
        )


def validate_chat_response(response_data: Dict[str, Any]):
    """
    Validate chat endpoint response structure.
    
    Expected structure:
    {
        "success": bool,
        "response": {
            "role": str ("assistant" | "user"),
            "content": str
        },
        "session_id": str (UUID, optional),
        "error": str | null
    }
    
    Args:
        response_data: Response data dictionary from chat endpoint
    
    Raises:
        AssertionError: If the response structure doesn't match expected format
    """
    validate_api_response_structure(
        response_data,
        ["success"],
        require_all=True
    )
    
    assert isinstance(response_data["success"], bool), (
        "success must be a boolean"
    )
    
    if response_data["success"]:
        assert "response" in response_data, (
            "Successful response must contain 'response' key"
        )
        
        response = response_data["response"]
        validate_api_response_structure(
            response,
            ["role", "content"],
            require_all=True
        )
        
        assert response["role"] in ["assistant", "user"], (
            f"Invalid role: {response['role']}"
        )
        
        assert isinstance(response["content"], str), (
            "content must be a string"
        )
        
        assert len(response["content"]) > 0, (
            "content must not be empty"
        )
    else:
        assert "error" in response_data, (
            "Unsuccessful response must contain 'error' key"
        )

