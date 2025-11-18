#!/usr/bin/env python3
"""
Demo script for the new AI Copilot functionality.
This script demonstrates how to use the new AssistantService class.
"""

import requests
import json
import time

# Configuration
BASE_URL = "http://localhost:5001/api/ai-copilot"
USER_ID = "demo_user_123"

# Headers for requests
headers = {
    "Content-Type": "application/json",
    "X-User-ID": USER_ID
}

def test_create_session():
    """Test creating a new conversation session."""
    print("=== Testing Session Creation ===")
    
    data = {
        "title": "Demo Strategy Session"
    }
    
    response = requests.post(f"{BASE_URL}/start-session", 
                           headers=headers, 
                           json=data)
    
    if response.status_code == 201:
        result = response.json()
        print(f"Session created successfully!")
        print(f"Session ID: {result['session_id']}")
        print(f"Conversation: {json.dumps(result['conversation'], indent=2)}")
        return result['session_id']
    else:
        print(f"Failed to create session: {response.text}")
        return None

def test_list_conversations():
    """Test listing all conversations."""
    print("\n=== Testing List Conversations ===")
    
    response = requests.get(f"{BASE_URL}/conversations", headers=headers)
    
    if response.status_code == 200:
        result = response.json()
        print(f"Found {len(result['conversations'])} conversations:")
        for conv in result['conversations']:
            print(f"  - {conv['title']} (ID: {conv['session_id']})")
        return result['conversations']
    else:
        print(f"Failed to list conversations: {response.text}")
        return []

def test_post_message(session_id, message):
    """Test posting a message to a conversation."""
    print(f"\n=== Testing Post Message ===")
    print(f"Message: {message}")
    
    data = {
        "message": message
    }
    
    response = requests.post(f"{BASE_URL}/conversations/{session_id}/message", 
                           headers=headers, 
                           json=data)
    
    if response.status_code == 200:
        result = response.json()
        print(f"Message posted successfully!")
        print(f"Assistant response: {result['response']['content']}")
        return result['response']
    else:
        print(f"Failed to post message: {response.text}")
        return None

def test_get_conversation(session_id):
    """Test getting conversation details and history."""
    print(f"\n=== Testing Get Conversation ===")
    
    response = requests.get(f"{BASE_URL}/conversations/{session_id}", headers=headers)
    
    if response.status_code == 200:
        result = response.json()
        print(f"Conversation retrieved successfully!")
        print(f"Title: {result['conversation']['title']}")
        print(f"Messages: {len(result['history'])}")
        for msg in result['history']:
            print(f"  {msg['role']}: {msg['content'][:100]}...")
        return result
    else:
        print(f"Failed to get conversation: {response.text}")
        return None

def test_generate_strategy(session_id):
    """Test generating a trading strategy."""
    print(f"\n=== Testing Strategy Generation ===")
    
    data = {
        "message": "I want to create a simple RSI strategy for Bitcoin. Buy when RSI is below 30, sell when it's above 70.",
        "strategy_name": "RSI_BTC_Strategy"
    }
    
    response = requests.post(f"{BASE_URL}/generate-strategy/{session_id}", 
                           headers=headers, 
                           json=data)
    
    if response.status_code == 200:
        result = response.json()
        print(f"Strategy generation request sent successfully!")
        print(f"Response: {result['data']['content']}")
        return result['data']
    else:
        print(f"Failed to generate strategy: {response.text}")
        return None

def main():
    """Run the demo."""
    print("AI Copilot Demo")
    print("=" * 50)
    
    # Test 1: Create a new session
    session_id = test_create_session()
    if not session_id:
        print("Cannot continue without a session ID")
        return
    
    # Test 2: List conversations
    conversations = test_list_conversations()
    
    # Test 3: Post a simple message
    test_post_message(session_id, "Hello! I'm interested in creating a trading strategy.")
    
    # Test 4: Get conversation details
    test_get_conversation(session_id)
    
    # Test 5: Generate a strategy
    test_generate_strategy(session_id)
    
    # Test 6: Post another message
    test_post_message(session_id, "Can you explain how the RSI indicator works?")
    
    print("\nDemo completed!")

if __name__ == "__main__":
    main()
