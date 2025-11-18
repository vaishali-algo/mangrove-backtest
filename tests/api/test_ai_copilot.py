"""
Integration tests for AI Copilot API endpoints.

This module contains integration tests that make real HTTP requests to
the running Flask application. These tests require Docker containers
(postgres and mangrove-app) to be running.

Tests cover the 6 working AI Copilot endpoints:
- configuration
- start_new_conversation
- list_conversations
- get_latest_conversation
- chat
- conversation history

Test Markers:
- @pytest.mark.slow: API tests with quick responses (<5s)
- @pytest.mark.integration: Full workflow tests (>5s)
"""

import pytest
import requests
import json
import time
import os
from typing import Dict, Any


@pytest.mark.slow
class TestAICopilotAPI:
    """Test class for AI Copilot API endpoints via real HTTP requests."""
    
    # Get API base route from environment, default to v1
    @classmethod
    def setup_class(cls):
        api_base_route = os.getenv('API_BASE_ROUTE', '/api/v1/')
        api_prefix = api_base_route.rstrip('/')
        cls.BASE_URL = f"http://localhost:5001{api_prefix}/ai-copilot"
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup for each test."""
        self.session = requests.Session()
        self.session_id = None
    
    def test_configuration_endpoint(self):
        """Test the configuration endpoint."""
        response = self.session.get(f"{self.BASE_URL}/configuration")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] is True
        assert "agentic_files" in data
        assert "context_files" in data
        assert "prompt_files" in data
        assert isinstance(data["agentic_files"], list)
        assert isinstance(data["context_files"], list)
        assert isinstance(data["prompt_files"], list)
        assert data["error"] is None
    
    def test_start_new_conversation(self):
        """Test starting a new conversation."""
        response = self.session.post(f"{self.BASE_URL}/start_new_conversation")
        
        assert response.status_code == 201
        data = response.json()
        
        assert data["success"] is True
        assert "conversation" in data
        assert "session_id" in data["conversation"]
        assert "openai_thread_id" in data["conversation"]
        assert "created_at" in data["conversation"]
        assert "title" in data["conversation"]
        assert data["error"] is None
        
        # Store session_id for other tests
        self.session_id = data["conversation"]["session_id"]
        assert self.session_id is not None
    
    def test_list_conversations(self):
        """Test listing all conversations."""
        response = self.session.get(f"{self.BASE_URL}/list_conversations")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] is True
        assert "conversations" in data
        assert isinstance(data["conversations"], list)
        
        # Should have at least one conversation from previous test
        if data["conversations"]:
            conversation = data["conversations"][0]
            assert "session_id" in conversation
            assert "openai_thread_id" in conversation
            assert "title" in conversation
            assert "created_at" in conversation
    
    def test_get_latest_conversation(self):
        """Test getting the latest conversation."""
        response = self.session.get(f"{self.BASE_URL}/get_latest_conversation")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] is True
        assert "conversation" in data
        assert "session_id" in data["conversation"]
        assert "openai_thread_id" in data["conversation"]
        assert "created_at" in data["conversation"]
        assert "title" in data["conversation"]
        assert data["error"] is None
    
    @pytest.mark.integration
    def test_chat_endpoint(self):
        """Test sending a chat message."""
        # First create a conversation
        conv_response = self.session.post(f"{self.BASE_URL}/start_new_conversation")
        assert conv_response.status_code == 201
        session_id = conv_response.json()["conversation"]["session_id"]
        
        # Send a chat message
        chat_data = {"message": "Hello, can you help me create a trading strategy?"}
        response = self.session.post(
            f"{self.BASE_URL}/chat/{session_id}",
            json=chat_data
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] is True
        assert "response" in data
        assert "role" in data["response"]
        assert "content" in data["response"]
        assert data["response"]["role"] == "assistant"
        assert len(data["response"]["content"]) > 0
    
    @pytest.mark.integration
    def test_conversation_history(self):
        """Test getting conversation history."""
        # First create a conversation and send a message
        conv_response = self.session.post(f"{self.BASE_URL}/start_new_conversation")
        assert conv_response.status_code == 201
        session_id = conv_response.json()["conversation"]["session_id"]
        
        # Send a chat message
        chat_data = {"message": "Hello, can you help me create a trading strategy?"}
        chat_response = self.session.post(
            f"{self.BASE_URL}/chat/{session_id}",
            json=chat_data
        )
        assert chat_response.status_code == 200
        
        # Get conversation history
        response = self.session.get(f"{self.BASE_URL}/conversations/{session_id}/history")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] is True
        assert "history" in data
        assert isinstance(data["history"], list)
        assert len(data["history"]) >= 2  # At least user and assistant messages
        
        # Check message structure
        for message in data["history"]:
            assert "role" in message
            assert "content" in message
            assert message["role"] in ["user", "assistant"]
            assert len(message["content"]) > 0
    
    def test_chat_invalid_session_id(self):
        """Test chat with invalid session ID - should return standardized error."""
        invalid_session_id = "00000000-0000-0000-0000-000000000000"
        chat_data = {"message": "Hello"}
        
        response = self.session.post(
            f"{self.BASE_URL}/chat/{invalid_session_id}",
            json=chat_data
        )
        
        # Should return 400 with standardized error format
        assert response.status_code == 400
        data = response.json()
        
        # Verify standardized error response format
        assert "error" in data  # Error category
        assert "message" in data  # Human-readable message
        assert "code" in data  # Error code
        assert data["error"] == "validation_error"
        assert "correlation_id" in data  # Should have correlation ID
    
    def test_conversation_history_invalid_session_id(self):
        """Test conversation history with invalid session ID - should return standardized error."""
        invalid_session_id = "00000000-0000-0000-0000-000000000000"
        
        response = self.session.get(f"{self.BASE_URL}/conversations/{invalid_session_id}/history")
        
        # Should return 400 with standardized error format
        assert response.status_code == 400
        data = response.json()
        
        # Verify standardized error response format
        assert "error" in data
        assert "message" in data
        assert "code" in data
        assert data["error"] == "validation_error"
        assert "correlation_id" in data
    
    def test_chat_missing_message(self):
        """Test chat with missing message field - should return standardized error."""
        # First create a conversation
        conv_response = self.session.post(f"{self.BASE_URL}/start_new_conversation")
        assert conv_response.status_code == 201
        session_id = conv_response.json()["conversation"]["session_id"]
        
        # Send chat without message
        response = self.session.post(
            f"{self.BASE_URL}/chat/{session_id}",
            json={}
        )
        
        # Should return 400 with standardized error format
        assert response.status_code == 400
        data = response.json()
        
        # Verify standardized error response format
        assert "error" in data
        assert "message" in data
        assert "code" in data
        assert data["error"] == "validation_error"
        assert data["code"] == "MISSING_FIELD"
        assert "message" in data["message"] or "message" in data.get("message", "")
        assert "correlation_id" in data


@pytest.mark.integration
class TestAICopilotIntegration:
    """Integration tests for complete AI Copilot workflows."""
    
    # Get API base route from environment, default to v1
    @classmethod
    def setup_class(cls):
        api_base_route = os.getenv('API_BASE_ROUTE', '/api/v1/')
        api_prefix = api_base_route.rstrip('/')
        cls.BASE_URL = f"http://localhost:5001{api_prefix}/ai-copilot"
    
    def test_complete_strategy_creation_workflow(self):
        """Test complete workflow from conversation to strategy creation."""
        session = requests.Session()
        
        # 1. Start new conversation
        conv_response = session.post(f"{self.BASE_URL}/start_new_conversation")
        assert conv_response.status_code == 201
        session_id = conv_response.json()["conversation"]["session_id"]
        
        # 2. Send initial message
        chat_data = {"message": "I want to create a simple moving average crossover strategy for Bitcoin on 1-hour timeframe."}
        chat_response = session.post(f"{self.BASE_URL}/chat/{session_id}", json=chat_data)
        assert chat_response.status_code == 200
        
        # 3. Send follow-up message
        follow_up_data = {"message": "Please generate the Python code and JSON configuration for this strategy."}
        follow_up_response = session.post(f"{self.BASE_URL}/chat/{session_id}", json=follow_up_data)
        assert follow_up_response.status_code == 200
        
        # 4. Get conversation history
        history_response = session.get(f"{self.BASE_URL}/conversations/{session_id}/history")
        assert history_response.status_code == 200
        history = history_response.json()["history"]
        assert len(history) >= 4  # At least 2 user messages and 2 assistant responses
        
        # 5. Verify conversation structure
        for i, message in enumerate(history):
            assert "role" in message
            assert "content" in message
            if i % 2 == 0:
                assert message["role"] == "user"
            else:
                assert message["role"] == "assistant"
    
    def test_multiple_conversations_isolation(self):
        """Test that multiple conversations are properly isolated."""
        session = requests.Session()
        
        # Create two separate conversations
        conv1_response = session.post(f"{self.BASE_URL}/start_new_conversation")
        assert conv1_response.status_code == 201
        session_id_1 = conv1_response.json()["conversation"]["session_id"]
        
        conv2_response = session.post(f"{self.BASE_URL}/start_new_conversation")
        assert conv2_response.status_code == 201
        session_id_2 = conv2_response.json()["conversation"]["session_id"]
        
        # Verify they have different session IDs
        assert session_id_1 != session_id_2
        
        # Send different messages to each conversation
        chat1_data = {"message": "This is conversation 1"}
        chat1_response = session.post(f"{self.BASE_URL}/chat/{session_id_1}", json=chat1_data)
        assert chat1_response.status_code == 200
        
        chat2_data = {"message": "This is conversation 2"}
        chat2_response = session.post(f"{self.BASE_URL}/chat/{session_id_2}", json=chat2_data)
        assert chat2_response.status_code == 200
        
        # Get histories and verify they are different
        history1_response = session.get(f"{self.BASE_URL}/conversations/{session_id_1}/history")
        assert history1_response.status_code == 200
        history1 = history1_response.json()["history"]
        
        history2_response = session.get(f"{self.BASE_URL}/conversations/{session_id_2}/history")
        assert history2_response.status_code == 200
        history2 = history2_response.json()["history"]
        
        # Verify conversations are isolated
        assert len(history1) == 2  # 1 user + 1 assistant
        assert len(history2) == 2  # 1 user + 1 assistant
        assert history1[0]["content"] != history2[0]["content"]


if __name__ == "__main__":
    # Run tests if executed directly
    pytest.main([__file__, "-v"])
