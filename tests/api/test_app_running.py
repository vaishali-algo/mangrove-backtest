"""
Test to verify Flask application is running before other API tests.

This test runs first to ensure the Flask app is accessible on the expected port.
All other API tests assume this test has passed.

File naming ensures this runs first (pytest runs tests in alphabetical order).
"""

import pytest
import requests
import os


@pytest.mark.slow
def test_flask_app_is_running():
    """
    Verify Flask application is running and accessible.
    
    This test must run first before all other API tests.
    If this test fails, all other API tests will be skipped.
    """
    # Get base URL from environment or use default
    base_url = os.getenv('FLASK_APP_URL', 'http://localhost:5001')
    health_endpoint = f"{base_url}/health"
    
    try:
        response = requests.get(health_endpoint, timeout=5)
        
        # App is running if we get any response (even 500 is OK - means app is up)
        assert response.status_code in [200, 500], \
            f"Flask app not responding correctly. Status: {response.status_code}"
        
        # If we get 200, verify it's a valid health response
        if response.status_code == 200:
            data = response.json()
            assert 'status' in data or 'service' in data, \
                "Health endpoint response missing expected fields"
        
    except requests.exceptions.ConnectionError:
        pytest.fail(
            f"Flask app is not running at {base_url}. "
            "Please start the Flask application before running API tests."
        )
    except requests.exceptions.Timeout:
        pytest.fail(
            f"Flask app at {base_url} did not respond within 5 seconds. "
            "The application may be running but not responding."
        )
    except Exception as e:
        pytest.fail(f"Unexpected error checking Flask app: {str(e)}")

