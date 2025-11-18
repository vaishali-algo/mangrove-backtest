"""
Unit tests for health endpoint.

Tests the health check endpoints with mocked dependencies:
- GET /health (root level)
- GET <API_BASE_ROUTE>/health (RESTX namespace)
- Database connectivity checks (healthy and unhealthy scenarios)
- OpenAI API connectivity checks (healthy and unhealthy scenarios)
- Response structure validation
- Overall status calculation
"""

import pytest
import json
import os
from unittest.mock import patch, MagicMock
from MangroveApp import create_app


@pytest.mark.slow
class TestHealthEndpoint:
    """Test cases for health endpoint using Flask test client with mocked dependencies."""
    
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
    
    @patch('MangroveApp.health.get_openai_client')
    @patch('MangroveApp.health.Utils.db_connect')
    def test_root_health_endpoint_healthy(self, mock_db_connect, mock_openai_client, client):
        """Test GET /health endpoint when all services are healthy."""
        # Mock database connection
        mock_conn = MagicMock()
        mock_cur = MagicMock()
        mock_conn.cursor.return_value = mock_cur
        mock_db_connect.return_value = mock_conn
        
        # Mock OpenAI client
        mock_client = MagicMock()
        mock_client.api_key = "test-api-key"
        mock_openai_client.return_value = mock_client
        
        response = client.get('/health')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        
        # Validate response structure
        assert 'status' in data
        assert 'service' in data
        assert 'version' in data
        assert 'checks' in data
        
        # Check overall status
        assert data['status'] == 'healthy'
        assert data['service'] == 'mangrove-app'
        assert data['version'] == '1.0.0'
        
        # Check individual service checks
        assert data['checks']['database']['status'] == 'healthy'
        assert data['checks']['database']['error'] is None
        assert data['checks']['openai']['status'] == 'healthy'
        assert data['checks']['openai']['error'] is None
    
    @patch('MangroveApp.health.get_openai_client')
    @patch('MangroveApp.health.Utils.db_connect')
    def test_api_health_endpoint_healthy(self, mock_db_connect, mock_openai_client, client, api_base_route):
        """Test GET <API_BASE_ROUTE>/health endpoint when all services are healthy."""
        # Mock database connection
        mock_conn = MagicMock()
        mock_cur = MagicMock()
        mock_conn.cursor.return_value = mock_cur
        mock_db_connect.return_value = mock_conn
        
        # Mock OpenAI client
        mock_client = MagicMock()
        mock_client.api_key = "test-api-key"
        mock_openai_client.return_value = mock_client
        
        response = client.get(f'{api_base_route}/health')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        
        # Validate response structure using utility
        from tests.utils.validators import validate_health_response
        validate_health_response(data)
        
        # Check overall status
        assert data['status'] == 'healthy'
    
    @patch('MangroveApp.health.get_openai_client')
    @patch('MangroveApp.health.Utils.db_connect')
    def test_health_endpoint_database_unhealthy(self, mock_db_connect, mock_openai_client, client):
        """Test health endpoint when database is unhealthy."""
        # Mock database connection failure
        mock_db_connect.side_effect = Exception("Database connection failed")
        
        # Mock OpenAI client (healthy)
        mock_client = MagicMock()
        mock_client.api_key = "test-api-key"
        mock_openai_client.return_value = mock_client
        
        response = client.get('/health')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        
        # Overall status should be unhealthy
        assert data['status'] == 'unhealthy'
        
        # Database check should be unhealthy
        assert data['checks']['database']['status'] == 'unhealthy'
        assert data['checks']['database']['error'] == 'Database connection failed'
        
        # OpenAI check should still be healthy
        assert data['checks']['openai']['status'] == 'healthy'
        assert data['checks']['openai']['error'] is None
    
    @patch('MangroveApp.health.get_openai_client')
    @patch('MangroveApp.health.Utils.db_connect')
    def test_health_endpoint_openai_unhealthy(self, mock_db_connect, mock_openai_client, client):
        """Test health endpoint when OpenAI is unhealthy."""
        # Mock database connection (healthy)
        mock_conn = MagicMock()
        mock_cur = MagicMock()
        mock_conn.cursor.return_value = mock_cur
        mock_db_connect.return_value = mock_conn
        
        # Mock OpenAI client failure (no API key)
        mock_client = MagicMock()
        mock_client.api_key = None
        mock_openai_client.return_value = mock_client
        
        response = client.get('/health')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        
        # Overall status should be unhealthy
        assert data['status'] == 'unhealthy'
        
        # Database check should be healthy
        assert data['checks']['database']['status'] == 'healthy'
        assert data['checks']['database']['error'] is None
        
        # OpenAI check should be unhealthy
        assert data['checks']['openai']['status'] == 'unhealthy'
        assert data['checks']['openai']['error'] == 'OpenAI API key not configured'
    
    @patch('MangroveApp.health.get_openai_client')
    @patch('MangroveApp.health.Utils.db_connect')
    def test_health_endpoint_both_unhealthy(self, mock_db_connect, mock_openai_client, client):
        """Test health endpoint when both services are unhealthy."""
        # Mock database connection failure
        mock_db_connect.side_effect = Exception("Database connection failed")
        
        # Mock OpenAI client failure (ValueError exception)
        mock_openai_client.side_effect = ValueError("OpenAI API key not found")
        
        response = client.get('/health')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        
        # Overall status should be unhealthy
        assert data['status'] == 'unhealthy'
        
        # Both checks should be unhealthy
        assert data['checks']['database']['status'] == 'unhealthy'
        assert data['checks']['database']['error'] == 'Database connection failed'
        assert data['checks']['openai']['status'] == 'unhealthy'
        assert data['checks']['openai']['error'] == 'OpenAI API key not found'
    
    @patch('MangroveApp.health.get_openai_client')
    @patch('MangroveApp.health.Utils.db_connect')
    def test_health_endpoint_openai_exception(self, mock_db_connect, mock_openai_client, client):
        """Test health endpoint when OpenAI check raises unexpected exception."""
        # Mock database connection (healthy)
        mock_conn = MagicMock()
        mock_cur = MagicMock()
        mock_conn.cursor.return_value = mock_cur
        mock_db_connect.return_value = mock_conn
        
        # Mock OpenAI client failure (unexpected exception)
        mock_openai_client.side_effect = Exception("Unexpected OpenAI error")
        
        response = client.get('/health')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        
        # Overall status should be unhealthy
        assert data['status'] == 'unhealthy'
        
        # Database check should be healthy
        assert data['checks']['database']['status'] == 'healthy'
        
        # OpenAI check should be unhealthy with error message
        assert data['checks']['openai']['status'] == 'unhealthy'
        assert 'OpenAI check failed' in data['checks']['openai']['error']
    
    @patch('MangroveApp.health.get_openai_client')
    @patch('MangroveApp.health.Utils.db_connect')
    def test_health_response_structure(self, mock_db_connect, mock_openai_client, client, api_base_route):
        """Test that health response has correct JSON structure."""
        # Mock database connection
        mock_conn = MagicMock()
        mock_cur = MagicMock()
        mock_conn.cursor.return_value = mock_cur
        mock_db_connect.return_value = mock_conn
        
        # Mock OpenAI client
        mock_client = MagicMock()
        mock_client.api_key = "test-api-key"
        mock_openai_client.return_value = mock_client
        
        response = client.get(f'{api_base_route}/health')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        
        # Use validator utility to check structure
        from tests.utils.validators import validate_health_response
        validate_health_response(data)
        
        # Additional assertions for specific fields
        assert data['status'] in ['healthy', 'unhealthy']
        assert isinstance(data['service'], str)
        assert isinstance(data['version'], str)
        assert isinstance(data['checks'], dict)
        assert 'database' in data['checks']
        assert 'openai' in data['checks']
        
        # Check that each service check has status and error fields
        for check_name in ['database', 'openai']:
            check_data = data['checks'][check_name]
            assert 'status' in check_data
            assert check_data['status'] in ['healthy', 'unhealthy']
            assert 'error' in check_data  # Can be None or string
    
    @patch('MangroveApp.health.get_openai_client')
    @patch('MangroveApp.health.Utils.db_connect')
    def test_health_overall_status_calculation_healthy(self, mock_db_connect, mock_openai_client, client):
        """Test overall status calculation when all checks pass."""
        # Mock both services as healthy
        mock_conn = MagicMock()
        mock_cur = MagicMock()
        mock_conn.cursor.return_value = mock_cur
        mock_db_connect.return_value = mock_conn
        
        mock_client = MagicMock()
        mock_client.api_key = "test-api-key"
        mock_openai_client.return_value = mock_client
        
        response = client.get('/health')
        data = json.loads(response.data)
        
        # When all checks pass, overall status should be healthy
        assert data['status'] == 'healthy'
    
    @patch('MangroveApp.health.get_openai_client')
    @patch('MangroveApp.health.Utils.db_connect')
    def test_health_overall_status_calculation_unhealthy(self, mock_db_connect, mock_openai_client, client):
        """Test overall status calculation when any check fails."""
        # Mock database as unhealthy, OpenAI as healthy
        mock_db_connect.side_effect = Exception("DB error")
        
        mock_client = MagicMock()
        mock_client.api_key = "test-api-key"
        mock_openai_client.return_value = mock_client
        
        response = client.get('/health')
        data = json.loads(response.data)
        
        # When any check fails, overall status should be unhealthy
        assert data['status'] == 'unhealthy'

