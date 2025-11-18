"""
Unit tests for AI Copilot API endpoints using Flask test client.

This module contains unit tests for Flask endpoints using the test client
with mocked dependencies. These tests do NOT require Docker to be running.

Tests cover request/response handling and error cases without external dependencies.
Marked as @pytest.mark.slow due to database interactions.
"""

import pytest
import json
from datetime import datetime
from unittest.mock import Mock, patch
from MangroveApp import create_app


@pytest.mark.slow
class TestAICopilotAPI:
    """Test cases for AI Copilot API endpoints using Flask test client."""
    
    @pytest.fixture
    def app(self):
        """Create Flask app for testing."""
        app = create_app()
        app.config['TESTING'] = True
        return app
    
    @pytest.fixture
    def client(self, app):
        """Create Flask test client."""
        return app.test_client()
    
    @pytest.fixture
    def api_base_route(self, app):
        """Get API base route from app config."""
        return app.config.get('API_BASE_ROUTE', '/api/v1/').rstrip('/')
    
    def test_configuration_endpoint(self, client, api_base_route):
        """Test configuration endpoint."""
        response = client.get(f'{api_base_route}/ai-copilot/configuration')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['success'] is True
        assert 'agentic_files' in data
        assert 'context_files' in data
        assert 'prompt_files' in data
        assert isinstance(data['agentic_files'], list)
        assert isinstance(data['context_files'], list)
        assert isinstance(data['prompt_files'], list)
    
    def test_start_conversation_endpoint(self, client, api_base_route):
        """Test start new conversation endpoint."""
        with patch('MangroveApp.domains.ai_copilot.services.get_openai_client') as mock_openai:
            # Mock OpenAI thread creation
            mock_thread = Mock()
            mock_thread.id = 'thread_test_123'
            mock_client = Mock()
            mock_client.beta.threads.create.return_value = mock_thread
            mock_openai.return_value = mock_client
            
            # Mock database operations
            with patch('MangroveApp.domains.ai_copilot.services._get_default_tenant') as mock_tenant:
                mock_tenant.return_value = ('org-123', 'user-456')
                with patch('MangroveApp.utils.utils.Utils.db_connect') as mock_db:
                    mock_conn = Mock()
                    mock_cur = Mock()
                    mock_conn.cursor.return_value = mock_cur
                    # Data layer now returns (id, created_at, updated_at) instead of just (created_at,)
                    mock_cur.fetchone.return_value = ('chat-id-123', datetime.now(), datetime.now())
                    mock_db.return_value = mock_conn
                
                    response = client.post(f'{api_base_route}/ai-copilot/start_new_conversation')
                    
                    assert response.status_code == 201
                    data = json.loads(response.data)
                    assert data['success'] is True
                    assert 'conversation' in data
                    assert 'session_id' in data['conversation']
                    assert 'openai_thread_id' in data['conversation']
    
    def test_list_conversations_endpoint(self, client, api_base_route):
        """Test list conversations endpoint."""
        with patch('MangroveApp.domains.ai_copilot.services._get_default_tenant') as mock_tenant:
            mock_tenant.return_value = ('org-123', 'user-456')
            with patch('MangroveApp.utils.utils.Utils.db_connect') as mock_db:
                mock_conn = Mock()
                mock_cur = Mock()
                mock_conn.cursor.return_value = mock_cur
                mock_cur.fetchall.return_value = [
                    ('session1', 'thread1', 'Test 1', datetime.now(), 'openai'),
                    ('session2', 'thread2', 'Test 2', datetime.now(), 'openai')
                ]
                mock_db.return_value = mock_conn
            
                response = client.get(f'{api_base_route}/ai-copilot/list_conversations')
                
                assert response.status_code == 200
                data = json.loads(response.data)
                assert data['success'] is True
                assert 'conversations' in data
                assert isinstance(data['conversations'], list)
    
    def test_get_latest_conversation_endpoint(self, client, api_base_route):
        """Test get latest conversation endpoint."""
        with patch('MangroveApp.domains.ai_copilot.services._get_default_tenant') as mock_tenant:
            mock_tenant.return_value = ('org-123', 'user-456')
            with patch('MangroveApp.utils.utils.Utils.db_connect') as mock_db:
                mock_conn = Mock()
                mock_cur = Mock()
                mock_conn.cursor.return_value = mock_cur
                mock_cur.fetchone.return_value = ('session_latest', 'thread_latest', 'Latest', datetime.now(), 'openai')
                mock_db.return_value = mock_conn
            
                response = client.get(f'{api_base_route}/ai-copilot/get_latest_conversation')
                
                assert response.status_code == 200
                data = json.loads(response.data)
                assert data['success'] is True
                assert 'conversation' in data
                assert 'session_id' in data['conversation']
    
    def test_chat_endpoint_missing_message(self, client, api_base_route):
        """Test chat endpoint with missing message."""
        response = client.post(f'{api_base_route}/ai-copilot/chat/test-session-id', json={})
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert data['error'] == 'validation_error'
        assert data['code'] == 'MISSING_FIELD'
        assert 'correlation_id' in data
    
    def test_chat_endpoint_invalid_session(self, client, api_base_route):
        """Test chat endpoint with invalid session ID."""
        with patch('MangroveApp.domains.ai_copilot.services._get_default_tenant') as mock_tenant:
            mock_tenant.return_value = ('org-123', 'user-456')
            with patch('MangroveApp.utils.utils.Utils.db_connect') as mock_db:
                mock_conn = Mock()
                mock_cur = Mock()
                mock_conn.cursor.return_value = mock_cur
                mock_cur.fetchone.return_value = None  # No conversation found
                mock_db.return_value = mock_conn
            
                response = client.post(
                    f'{api_base_route}/ai-copilot/chat/invalid-session',
                    json={'message': 'Hello'}
                )

                assert response.status_code == 400
                data = json.loads(response.data)
                assert data['error'] == 'validation_error'
                assert data['code'] == 'MISSING_FIELD'
                assert 'correlation_id' in data
    
    def test_conversation_history_endpoint_invalid_session(self, client, api_base_route):
        """Test conversation history endpoint with invalid session."""
        with patch('MangroveApp.domains.ai_copilot.services._get_default_tenant') as mock_tenant:
            mock_tenant.return_value = ('org-123', 'user-456')
            with patch('MangroveApp.utils.utils.Utils.db_connect') as mock_db:
                mock_conn = Mock()
                mock_cur = Mock()
                mock_conn.cursor.return_value = mock_cur
                mock_cur.fetchone.return_value = None  # No conversation found
                mock_db.return_value = mock_conn
            
                response = client.get(f'{api_base_route}/ai-copilot/conversations/invalid-session/history')

                assert response.status_code == 400
                data = json.loads(response.data)
                assert data['error'] == 'validation_error'
                assert data['code'] == 'MISSING_FIELD'
                assert 'correlation_id' in data

