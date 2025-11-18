"""API tests for indicators endpoints using HTTP requests to running Flask app."""
import pytest
import requests
import json
import os


@pytest.fixture(scope="class")
def base_url():
    """Get base URL for API requests."""
    base = os.getenv('FLASK_APP_URL', 'http://localhost:5001')
    api_prefix = os.getenv('API_BASE_ROUTE', '/api/v1/').rstrip('/')
    return f"{base}{api_prefix}/indicators"


@pytest.fixture
def sample_market_data():
    """Sample market data for testing."""
    return [
        {"Close": 100, "Open": 99, "High": 101, "Low": 99},
        {"Close": 102, "Open": 100, "High": 103, "Low": 100},
        {"Close": 101, "Open": 102, "High": 103, "Low": 100},
        {"Close": 103, "Open": 101, "High": 104, "Low": 101},
        {"Close": 105, "Open": 103, "High": 106, "Low": 103},
        {"Close": 104, "Open": 105, "High": 106, "Low": 104},
    ]


@pytest.mark.fast
class TestSignalsListEndpoint:
    """Tests for GET /api/v1/indicators/signals endpoint."""
    
    def test_list_signals_success(self, base_url):
        """Test listing all signals."""
        response = requests.get(f"{base_url}/signals")
        assert response.status_code == 200
        data = response.json()
        assert "signals" in data
        assert "total" in data
        assert "limit" in data
        assert "offset" in data
        assert len(data["signals"]) > 0
    
    def test_list_signals_includes_built_in(self, base_url):
        """Test that built-in signals are listed."""
        response = requests.get(f"{base_url}/signals")
        data = response.json()
        signal_names = [s["name"] for s in data["signals"]]
        assert "is_above_sma" in signal_names
    
    def test_list_signals_pagination(self, base_url):
        """Test listing signals with pagination."""
        response = requests.get(f"{base_url}/signals?limit=2&offset=0")
        assert response.status_code == 200
        data = response.json()
        assert data["limit"] == 2
        assert data["offset"] == 0
        # Built-in signals (3) are always included, so we'll have at least 3
        # Pagination applies to database signals only
        assert len(data["signals"]) >= 3


@pytest.mark.fast
class TestSignalDetailEndpoint:
    """Tests for GET /api/v1/indicators/signals/<name> endpoint."""
    
    def test_get_signal_success(self, base_url):
        """Test getting signal details."""
        response = requests.get(f"{base_url}/signals/is_above_sma")
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "is_above_sma"
    
    def test_get_signal_not_found(self, base_url):
        """Test getting non-existent signal."""
        response = requests.get(f"{base_url}/signals/nonexistent")
        assert response.status_code == 404
        data = response.json()
        assert "error" in data or "message" in data


@pytest.mark.fast
class TestEvaluateSignalEndpoint:
    """Tests for POST /api/v1/indicators/signals/<name>/evaluate endpoint."""
    
    def test_evaluate_signal_success(self, base_url, sample_market_data):
        """Test evaluating a signal."""
        payload = {
            "market_data": sample_market_data,
            "parameters": {"period": 2}
        }
        response = requests.post(
            f"{base_url}/signals/is_above_sma/evaluate",
            json=payload
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "result" in data
    
    def test_evaluate_signal_not_found(self, base_url, sample_market_data):
        """Test evaluating non-existent signal."""
        payload = {
            "market_data": sample_market_data,
            "parameters": {"period": 2}
        }
        response = requests.post(
            f"{base_url}/signals/nonexistent/evaluate",
            json=payload
        )
        assert response.status_code == 404
    
    def test_evaluate_signal_empty_body(self, base_url):
        """Test evaluation with empty body."""
        response = requests.post(f"{base_url}/signals/is_above_sma/evaluate")
        assert response.status_code in [400, 415]
    
    def test_evaluate_signal_missing_market_data(self, base_url):
        """Test evaluation with missing market data."""
        payload = {"parameters": {"period": 2}}
        response = requests.post(
            f"{base_url}/signals/is_above_sma/evaluate",
            json=payload
        )
        assert response.status_code == 400


@pytest.mark.fast
class TestValidateParamsEndpoint:
    """Tests for POST /api/v1/indicators/signals/<name>/validate-params endpoint."""
    
    def test_validate_valid_params(self, base_url):
        """Test validation of valid parameters."""
        payload = {"parameters": {"period": 20}}
        response = requests.post(
            f"{base_url}/signals/is_above_sma/validate-params",
            json=payload
        )
        assert response.status_code == 200
        data = response.json()
        assert data["valid"] is True
    
    def test_validate_invalid_params(self, base_url):
        """Test validation of invalid parameters."""
        payload = {"parameters": {"period": "invalid"}}
        response = requests.post(
            f"{base_url}/signals/is_above_sma/validate-params",
            json=payload
        )
        assert response.status_code == 400
    
    def test_validate_empty_body(self, base_url):
        """Test validation with empty body."""
        response = requests.post(
            f"{base_url}/signals/is_above_sma/validate-params"
        )
        assert response.status_code in [400, 415]


@pytest.mark.fast
class TestSearchSignalsEndpoint:
    """Tests for POST /api/v1/indicators/signals/search endpoint."""
    
    def test_search_by_name(self, base_url):
        """Test searching signals by name."""
        payload = {
            "query": "sma",
            "search_type": "name",
            "limit": 10,
            "offset": 0
        }
        response = requests.post(
            f"{base_url}/signals/search",
            json=payload
        )
        assert response.status_code == 200
        data = response.json()
        assert "signals" in data
        assert "total" in data
        assert "search_type" in data
        assert data["search_type"] == "name"
    
    def test_search_by_keywords(self, base_url):
        """Test searching signals by keywords."""
        payload = {
            "query": "moving average",
            "search_type": "keywords",
            "limit": 10
        }
        response = requests.post(
            f"{base_url}/signals/search",
            json=payload
        )
        assert response.status_code == 200
        data = response.json()
        assert "signals" in data
        assert data["search_type"] == "keywords"
    
    def test_search_missing_query(self, base_url):
        """Test search with missing query."""
        payload = {
            "search_type": "name"
        }
        response = requests.post(
            f"{base_url}/signals/search",
            json=payload
        )
        assert response.status_code == 400
    
    def test_search_invalid_search_type(self, base_url):
        """Test search with invalid search_type."""
        payload = {
            "query": "test",
            "search_type": "invalid"
        }
        response = requests.post(
            f"{base_url}/signals/search",
            json=payload
        )
        assert response.status_code == 400
    
    def test_search_empty_body(self, base_url):
        """Test search with empty body."""
        response = requests.post(f"{base_url}/signals/search")
        assert response.status_code in [400, 415]
