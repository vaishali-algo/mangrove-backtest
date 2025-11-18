"""API integration tests for strategies endpoints using HTTP requests to running Flask app."""
import pytest
import requests
import json
import os


@pytest.fixture(scope="class")
def base_url():
    """Get base URL for API requests."""
    base = os.getenv('FLASK_APP_URL', 'http://localhost:5001')
    api_prefix = os.getenv('API_BASE_ROUTE', '/api/v1/').rstrip('/')
    return f"{base}{api_prefix}/strategies"


@pytest.fixture
def headers(default_user, default_org):
    """Standard headers with user context."""
    return {
        'X-User-ID': str(default_user['id']),
        'X-Org-ID': str(default_org['id']),
        'Content-Type': 'application/json'
    }


@pytest.mark.fast
class TestStrategyAPI:
    """Integration tests for strategies API endpoints."""

    def test_create_strategy_success(self, base_url, headers, clean_strategies_table):
        """Test creating a strategy successfully."""
        payload = {
            'name': 'test_sma_cross',
            'org_id': headers['X-Org-ID'],
            'asset': 'BTC',
            'rules': {
                'entry': [{'type': 'sma_cross_entry', 'timeframe': '1H', 'params': {'fast': 12, 'slow': 24}}],
                'exit': [{'type': 'sma_cross_exit', 'timeframe': '1H', 'params': {'fast': 12, 'slow': 24}}]
            }
        }
        
        response = requests.post(
            base_url,
            headers=headers,
            json=payload
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data['success'] is True
        assert data['strategy']['name'] == 'test_sma_cross'
        assert data['strategy']['asset'] == 'BTC'
        assert data['strategy']['id'] is not None
    
    def test_create_strategy_missing_headers(self, base_url, default_org):
        """Test create fails without required headers."""
        payload = {
            'name': 'test',
            'org_id': str(default_org['id']),
            'asset': 'BTC',
            'rules': {}
        }
        
        response = requests.post(
            base_url,
            json=payload
        )
        
        assert response.status_code == 400
    
    def test_create_strategy_missing_fields(self, base_url, headers):
        """Test create fails with missing required fields."""
        payload = {'name': 'test'}
        
        response = requests.post(
            base_url,
            headers=headers,
            json=payload
        )
        
        assert response.status_code == 400
        data = response.json()
        assert 'error' in data
    
    def test_list_strategies(self, base_url, headers, clean_strategies_table):
        """Test listing strategies."""
        # Create a strategy first
        create_payload = {
            'name': 'strategy_to_list',
            'org_id': headers['X-Org-ID'],
            'asset': 'ETH',
            'rules': {'entry': [], 'exit': []}
        }
        requests.post(
            base_url,
            headers=headers,
            json=create_payload
        )
        
        # List strategies
        response = requests.get(
            base_url,
            headers=headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data['success'] is True
        assert 'strategies' in data
        assert isinstance(data['strategies'], list)
    
    def test_list_strategies_missing_headers(self, base_url):
        """Test list fails without required headers."""
        response = requests.get(base_url)
        assert response.status_code == 400
    
    def test_get_strategy_success(self, base_url, headers, clean_strategies_table):
        """Test getting a specific strategy."""
        # Create a strategy first
        create_payload = {
            'name': 'strategy_to_get',
            'org_id': headers['X-Org-ID'],
            'asset': 'BTC',
            'rules': {'entry': [], 'exit': []}
        }
        create_response = requests.post(
            base_url,
            headers=headers,
            json=create_payload
        )
        strategy_id = create_response.json()['strategy']['id']
        
        # Get the strategy
        response = requests.get(
            f'{base_url}/{strategy_id}',
            headers=headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data['success'] is True
        assert data['strategy']['name'] == 'strategy_to_get'
    
    def test_get_strategy_not_found(self, base_url, headers):
        """Test getting non-existent strategy."""
        response = requests.get(
            f'{base_url}/99999999-9999-9999-9999-999999999999',
            headers=headers
        )
        
        assert response.status_code == 404
    
    def test_delete_strategy_success(self, base_url, headers, clean_strategies_table):
        """Test deleting a strategy."""
        # Create a strategy first
        create_payload = {
            'name': 'strategy_to_delete',
            'org_id': headers['X-Org-ID'],
            'asset': 'BTC',
            'rules': {'entry': [], 'exit': []}
        }
        create_response = requests.post(
            base_url,
            headers=headers,
            json=create_payload
        )
        strategy_id = create_response.json()['strategy']['id']
        
        # Delete the strategy
        response = requests.delete(
            f'{base_url}/{strategy_id}',
            headers=headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data['success'] is True
    
    def test_delete_strategy_not_found(self, base_url, headers):
        """Test deleting non-existent strategy."""
        response = requests.delete(
            f'{base_url}/99999999-9999-9999-9999-999999999999',
            headers=headers
        )
        
        assert response.status_code == 404
