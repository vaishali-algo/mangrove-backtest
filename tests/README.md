# Test Infrastructure Documentation

## Overview

This directory contains test infrastructure and test suites for the MangroveApp service. The test framework uses pytest and is configured to work with a separate test database.

## Test Directory Structure

```
tests/
  api/                   # Integration tests (real HTTP requests)
    test_ai_copilot.py   # AI Copilot API integration tests
  unit/                  # Unit tests (mocked dependencies)
    test_ai_copilot.py   # AI Copilot API unit tests
  conftest.py            # Shared pytest fixtures and configuration
  README.md              # This documentation
```

## Prerequisites

### 1. Install Dependencies

Install development dependencies including pytest:

```bash
pip install -e ".[dev]"
```

Or manually:

```bash
pip install -r requirements-dev.txt
```

### 2. Set Up Test Database

The test infrastructure uses a separate test database to avoid conflicts with development data.

#### Option A: Using TEST_DB_NAME Environment Variable

Set `TEST_DB_NAME` in your `.env` file:

```bash
TEST_DB_NAME=mangrove_test_db
```

#### Option B: Automatic Naming

If `TEST_DB_NAME` is not set, the test infrastructure will use `{DB_NAME}_test` (e.g., if `DB_NAME=mangrove_db`, it will use `mangrove_db_test`).

#### Create the Test Database

Connect to PostgreSQL and create the test database:

```sql
CREATE DATABASE mangrove_test_db;
```

Then run the schema initialization script to set up tables:

```bash
psql -h localhost -U postgres -d mangrove_test_db -f scripts/mangrove_schema.sql
```

Or if using Docker:

```bash
docker exec -i <postgres_container> psql -U postgres -d mangrove_test_db < scripts/mangrove_schema.sql
```

### 3. Environment Variables

Ensure the following environment variables are set in your `.env` file:

```bash
DB_HOST=localhost
DB_PORT=5432
DB_NAME=mangrove_db          # Development database
TEST_DB_NAME=mangrove_test_db # Test database (optional, defaults to DB_NAME_test)
DB_USER=postgres
DB_PASSWORD=postgres
```

## Running Tests

### Run All Tests

```bash
pytest
```

### Run Tests with Verbose Output

```bash
pytest -v
```

### Run Tests for a Specific Domain

```bash
pytest tests/domains/ai_copilot/
```

### Run AI Copilot Tests

The AI Copilot tests are split into two types:

**Integration Tests** (`tests/api/test_ai_copilot.py`):
- Make real HTTP requests to the running Flask application
- Require Docker containers (postgres and mangrove-app) to be running
- Test the complete request/response cycle with real database and OpenAI interactions
- Cover 11 test cases for the 6 AI Copilot endpoints

```bash
# Ensure Docker containers are running
docker-compose up -d

# Run integration tests
pytest tests/api/test_ai_copilot.py -v
```

**Unit Tests** (`tests/unit/test_ai_copilot.py`):
- Use Flask test client with mocked dependencies
- Do NOT require Docker or external services
- Fast, isolated tests for request/response handling and error cases
- Cover 7 test cases for error handling and edge cases

```bash
# Run unit tests (Docker not required)
pytest tests/unit/test_ai_copilot.py -v
```

**Run Both Test Suites**:

```bash
# Run all AI Copilot tests (requires Docker for integration tests)
pytest tests/api/test_ai_copilot.py tests/unit/test_ai_copilot.py -v
```

**AI Copilot Endpoints Tested**:
- `GET /api/ai-copilot/configuration` - Get configuration files
- `POST /api/ai-copilot/start_new_conversation` - Start a new conversation
- `GET /api/ai-copilot/list_conversations` - List all conversations
- `GET /api/ai-copilot/get_latest_conversation` - Get the latest conversation
- `POST /api/ai-copilot/chat/<session_id>` - Send a chat message
- `GET /api/ai-copilot/conversations/<session_id>/history` - Get conversation history

### Run Tests by Suite

The test suite uses optimized markers for selective test execution:

```bash
# Run fast tests only (pre-commit, <0.25s)
pytest --test-suite=fast

# Run fast + slow tests (local validation)
pytest --test-suite=slow

# Run fast + slow + integration tests (full validation)
pytest --test-suite=integration

# Run only performance tests
pytest --test-suite=performance

# Run all tests (CI/CD on PRs)
pytest --test-suite=all
```

**Test Suite Categories:**
- **fast**: Unit tests with mocked dependencies (<0.1s per test)
- **slow**: Tests with database operations (0.1-5s per test)
- **integration**: Full workflow tests with external services (>5s per test)
- **performance**: Performance profiling and benchmarking tests

**Environment Variable:**
Set `TEST_SUITE` environment variable to control which suite runs:
```bash
export TEST_SUITE=fast
pytest
```

### Run a Specific Test File

```bash
pytest tests/domains/ai_copilot/test_specific.py
```

### Run Tests and Show Coverage

```bash
pytest --cov=MangroveApp --cov-report=html
```

### Collect Tests Only (Verify Configuration)

```bash
pytest --collect-only
```

## Test Fixtures

The `tests/conftest.py` file provides several shared fixtures:

### Database Fixtures

- **`test_db_conn`**: Provides a database connection to the test database. Automatically rolled back after each test.
- **`db_transaction`**: Automatically manages database transactions with savepoint rollback (autouse fixture).
- **`test_db`**: Context manager for test database operations.
- **`seed_test_db`**: Ensures test database has required seed data (default org and user). Runs once per test session.
- **`default_org`**: Provides default organization data from test database.
- **`default_user`**: Provides default user data from test database.

### Flask Application Fixtures

- **`test_app`**: Provides Flask application instance configured for testing.
- **`test_client`**: Provides Flask test client for making HTTP requests.

### Mock Fixtures

- **`mock_openai_client`**: Provides a mocked OpenAI client with all necessary methods and attributes for testing.

## Test Utilities

The `tests/utils/` module provides utilities for generating test data and validating API responses.

### Test Data Generators

Located in `tests/utils/test_data_generators.py`:

- **`generate_uuid()`**: Generate a UUID string
- **`generate_session_id()`**: Generate a session ID (UUID format)
- **`generate_timestamp()`**: Generate an ISO format timestamp
- **`generate_thread_id()`**: Generate an OpenAI thread ID (with "thread_" prefix)
- **`generate_test_org(org_id, name)`**: Generate test organization data
- **`generate_test_user(user_id, org_id, name, email)`**: Generate test user data

### API Response Validators

Located in `tests/utils/validators.py`:

- **`assert_response_status(response, expected_status)`**: Assert HTTP status code
- **`validate_api_response_structure(response_data, expected_keys, require_all)`**: Validate response contains expected keys
- **`validate_health_response(response_data)`**: Validate health endpoint response structure
- **`validate_conversation_response(response_data, require_conversation)`**: Validate conversation endpoint response structure
- **`validate_chat_response(response_data)`**: Validate chat endpoint response structure

### Example Usage

#### Using Test Data Generators

```python
from tests.utils import generate_session_id, generate_thread_id, generate_test_user

def test_example():
    """Example test using data generators."""
    session_id = generate_session_id()
    thread_id = generate_thread_id()
    test_user = generate_test_user(name="Custom User", email="user@test.com")
    
    # Use generated data in your test
    assert session_id is not None
    assert thread_id.startswith("thread_")
    assert test_user["email"] == "user@test.com"
```

#### Using Response Validators

```python
from tests.utils import assert_response_status, validate_health_response

def test_health_endpoint(test_client):
    """Example test using response validators."""
    response = test_client.get('/api/health')
    
    # Assert status code
    assert_response_status(response, 200)
    
    # Validate response structure
    data = response.get_json()
    validate_health_response(data)
    
    # Additional assertions
    assert data["status"] == "healthy"
```

#### Using Fixtures with Utilities

```python
from tests.utils import validate_conversation_response, generate_session_id

def test_conversation_example(test_client, default_org, default_user):
    """Example test combining fixtures and utilities."""
    # Use test_client to make API calls
    response = test_client.get('/api/health')
    assert_response_status(response, 200)
    
    # Use default_org and default_user for test data
    org_id = default_org['id']
    user_id = default_user['id']
    
    # Generate test data
    session_id = generate_session_id()
    
    # Validate responses
    data = response.get_json()
    validate_health_response(data)
```

## Test Isolation

Tests are isolated from each other using database transaction rollback:

1. Each test runs within a database savepoint.
2. After the test completes, the transaction is rolled back to the savepoint.
3. This ensures tests don't interfere with each other and don't leave test data in the database.

## Test Markers

Tests are marked with the following markers for categorization and selective execution:

- `@pytest.mark.fast`: Fast unit tests (<0.1s, mocked dependencies)
- `@pytest.mark.slow`: Slow tests (0.1-5s, database operations)
- `@pytest.mark.integration`: Integration tests (>5s, full workflows)
- `@pytest.mark.performance`: Performance and profiling tests

Example:

```python
@pytest.mark.fast
class TestMyFunctions:
    """Fast unit tests with mocked dependencies."""
    def test_example(self):
        pass

@pytest.mark.slow
class TestDatabaseOperations:
    """Slow tests with database interactions."""
    def test_example(self):
        pass

@pytest.mark.integration
class TestFullWorkflow:
    """Integration tests with external services."""
    def test_example(self):
        pass
```

## Writing New Tests

### Test File Structure

**Integration Tests (Real HTTP)**:

```python
"""Integration tests for API endpoints."""

import pytest
import requests


class TestAPIEndpoint:
    """Test class for API endpoints via real HTTP."""
    
    BASE_URL = "http://localhost:5001/api/endpoint"
    
    def test_endpoint(self):
        """Test endpoint with real HTTP request."""
        response = requests.get(self.BASE_URL)
        assert response.status_code == 200
```

**Unit Tests (Flask Test Client)**:

```python
"""Unit tests for API endpoints using Flask test client."""

import pytest
from unittest.mock import patch
from MangroveApp import create_app


class TestAPIEndpoint:
    """Test class using Flask test client."""
    
    @pytest.fixture
    def client(self):
        """Create Flask test client."""
        app = create_app()
        app.config['TESTING'] = True
        return app.test_client()
    
    @patch('module.dependency')
    def test_endpoint(self, mock_dependency, client):
        """Test endpoint with mocked dependencies."""
        mock_dependency.return_value = "mocked_value"
        response = client.get('/api/endpoint')
        assert response.status_code == 200
```

### Best Practices

1. **Use fixtures**: Leverage existing fixtures rather than creating database connections manually.
2. **Mark tests appropriately**: Use test markers to categorize tests.
3. **Keep tests isolated**: Don't rely on test execution order or shared state.
4. **Clean up**: The transaction rollback fixture handles cleanup automatically, but clean up any external resources you create.

## Troubleshooting

### Integration Tests Require Docker

If integration tests (`tests/api/test_ai_copilot.py`) fail with connection errors:

1. Ensure Docker containers are running: `docker-compose ps`
2. Verify containers are healthy: `docker-compose logs mangrove-app`
3. Check that the Flask app is accessible: `curl http://localhost:5001/api/ai-copilot/configuration`
4. Ensure postgres container is running: `docker-compose logs postgres`

### Database Connection Errors

If you see database connection errors:

1. Verify test database exists: `psql -h localhost -U postgres -l | grep test`
2. Verify environment variables are set correctly.
3. Ensure PostgreSQL is running and accessible.

### Import Errors

If you see import errors:

1. Ensure you're running tests from the project root directory.
2. Verify the package is installed: `pip install -e .`
3. Check that `src/MangroveApp` is in your Python path.

### Fixture Errors

If fixtures are not found:

1. Ensure `tests/conftest.py` is in the test directory.
2. Check that fixture names match exactly.
3. Verify fixture dependencies are available.

## Pre-Commit Hook

A git pre-commit hook is configured to automatically run pytest before each commit. If tests fail, the commit will be aborted.

**Default Behavior:**
- Runs only the **fast test suite** (<0.25s total execution time)
- Provides sub-second feedback for quick iteration
- Does NOT require Docker or external services

**Override for Full Testing:**
Set `TEST_SUITE` environment variable to run different suites:
```bash
# Run all tests before commit (requires Docker)
TEST_SUITE=all git commit -m "your message"

# Run fast + slow tests before commit (requires DB)
TEST_SUITE=slow git commit -m "your message"
```

**Bypass Hook (not recommended):**
```bash
git commit --no-verify
```

**Note:** The pre-commit hook uses the same test suite selection as CI/CD, ensuring consistency between local development and automated testing.

## Continuous Integration

Tests run automatically on every push and pull request via GitHub Actions. The workflow is configured in `.github/workflows/tests.yaml`.

### Test Suite Selection in CI/CD

The CI/CD pipeline uses optimized test suite selection:

- **On Push**: Runs **fast suite** only (sub-second feedback)
- **On Pull Request**: Runs **all tests** (comprehensive validation)
- **Override**: Set `TEST_SUITE` environment variable in workflow to override

This strategy provides fast feedback for regular commits while ensuring thorough testing before merging.

### CI Environment Setup

The GitHub Actions workflow:
1. **Sets up Docker environment** with Buildx
2. **Builds application container** with dependencies
3. **Launches PostgreSQL 15** via Docker Compose
4. **Creates test database** (`mangrove_test_db`) automatically
5. **Initializes schema** using `scripts/mangrove_schema.sql`
6. **Runs tests inside Docker** with appropriate test suite

### Required GitHub Secrets

The following secrets must be configured in GitHub repository settings:

- **`OPENAI_API_KEY`**: OpenAI API key for tests that interact with OpenAI (used by health endpoint tests)

### Environment Variables in CI

The workflow sets the following environment variables:
- `DB_HOST`: localhost (PostgreSQL service)
- `DB_PORT`: 5432
- `DB_NAME`: mangrove_db
- `DB_USER`: postgres
- `DB_PASSWORD`: postgres
- `TEST_DB_NAME`: mangrove_test_db
- `OPENAI_API_KEY`: From GitHub Secrets
- `LOGGING_LEVEL`: INFO
- `LOG_TO_FILE`: false
- `LOG_TO_CLOUD`: false

### Viewing Test Results

- **GitHub Actions**: Check the "Actions" tab in the repository
- **Status Badge**: View test status in README.md badge
- **Pull Requests**: Test status appears as a check on PRs

### Troubleshooting CI Failures

1. **Database Connection Errors**: Ensure PostgreSQL service is healthy before tests run
2. **Missing Secrets**: Verify `OPENAI_API_KEY` is set in repository secrets
3. **Schema Errors**: Check that `scripts/mangrove_schema.sql` is valid SQL
4. **Import Errors**: Ensure all dependencies are listed in `requirements.txt` and `requirements-dev.txt`

### Branch Protection

Configure branch protection rules in GitHub repository settings to require passing tests before merging:
1. Go to Settings > Branches > Branch protection rules
2. Add rule for `dev` and `main` branches
3. Enable "Require status checks to pass before merging"
4. Select the "Tests" workflow

