"""
Pytest configuration and fixtures for all tests.

This module provides common fixtures and configuration for testing, including:
- Flask application and test client
- Database connections and transaction management
- Default tenant data (org, user)
- Mock objects and test data
- Test suite selection logic (fast, slow, integration, performance, all)
"""

import pytest
import os
import psycopg2
from contextlib import contextmanager
from unittest.mock import Mock, MagicMock
from MangroveApp import create_app
from MangroveApp.domains.ai_copilot.domain_models import WorkingContext
from MangroveApp.utils.structured_logger import get_structured_logger


# ============================================================================
# TEST SUITE SELECTION LOGIC
# ============================================================================

def pytest_addoption(parser):
    """Add custom command-line options for test suite selection."""
    parser.addoption(
        "--test-suite",
        action="store",
        default=os.getenv("TEST_SUITE", "fast"),
        help="Test suite to run: fast, slow, integration, performance, all (default: fast or TEST_SUITE env var)"
    )


def pytest_collection_modifyitems(config, items):
    """
    Modify test collection based on --test-suite option.
    
    Test suite categories:
    - fast: Only fast tests (<0.1s, mocked dependencies)
    - slow: Fast + slow tests (includes database operations)
    - integration: Fast + slow + integration tests (full workflows)
    - performance: Only performance tests
    - all: All tests (default for PRs)
    """
    test_suite = config.getoption("--test-suite")
    
    # Define which markers to skip for each test suite
    skip_markers = {
        "fast": ["slow", "integration", "performance"],
        "slow": ["integration", "performance"],
        "integration": ["performance"],
        "performance": [],  # Only run performance tests
        "all": []  # Run everything
    }
    
    markers_to_skip = skip_markers.get(test_suite, [])
    
    for item in items:
        # Skip marked tests based on suite selection
        for marker in markers_to_skip:
            if marker in item.keywords:
                skip_reason = f"Skipping {marker} tests (test suite: {test_suite})"
                item.add_marker(pytest.mark.skip(reason=skip_reason))
        
        # Special case: if test_suite is "performance", ONLY run performance tests
        if test_suite == "performance" and "performance" not in item.keywords:
            item.add_marker(pytest.mark.skip(reason="Only running performance tests"))


@pytest.fixture(autouse=True, scope="session")
def load_signals_metadata():
    """
    Auto-load signals metadata once per test session.
    
    This ensures the metadata cache is populated with default signals
    even when tests don't create a Flask app (which normally calls load_signals_metadata).
    Only loads once per session to avoid repeated database connection attempts.
    """
    from MangroveApp.domains.indicators.services import load_signals_metadata, _signal_metadata_cache
    
    # Only load if cache is empty (avoid reloading if already populated)
    if len(_signal_metadata_cache) == 0:
        try:
            load_signals_metadata()
        except Exception:
            # If DB is unavailable, function should fall back to defaults from JSON
            # If it still fails, that's OK - tests will handle empty cache
            pass


@pytest.fixture
def logger():
    """Provide test logger with structured logging, DEBUG level."""
    return get_structured_logger("test")


@pytest.fixture
def sample_context():
    """Provide sample WorkingContext for testing."""
    return WorkingContext(
        session_id="test-123",
        current_mode="collect_user_input",
        strategy_request={},
        clarification_answers={},
        rules_needed=[],
        generated_rules={},
        metadata={}
    )


@pytest.fixture
def mock_mcp_client():
    """Provide mocked MCP client for testing."""
    mock_client = Mock()
    mock_client.call_function = Mock(return_value={"result": "mock_result"})
    mock_client.create_thread = Mock(return_value="thread_123")
    mock_client.get_available_functions = Mock(return_value=["get_reference_context"])
    return mock_client


@pytest.fixture
def mock_openai_client():
    """Provide mocked OpenAI client for testing.
    
    Includes all methods needed for AI Copilot endpoints and health checks.
    The api_key attribute is included for health endpoint validation.
    """
    mock_client = Mock()
    mock_client.api_key = "test-api-key-12345"  # For health endpoint checks
    mock_client.beta.threads.create = Mock(return_value=Mock(id="thread_123"))
    mock_client.beta.threads.messages.create = Mock()
    mock_client.beta.threads.runs.create = Mock(return_value=Mock(id="run_123"))
    mock_client.beta.threads.runs.retrieve = Mock(return_value=Mock(status="completed"))
    mock_client.beta.threads.messages.list = Mock(return_value=Mock(data=[Mock(content=[Mock(text=Mock(value="test response"))])]))
    return mock_client


@pytest.fixture
def sample_strategy_request():
    """Provide sample strategy request data for testing."""
    return {
        "raw_input": "I want to create a BTC strategy using SMA crossover on 1h timeframe",
        "asset": "BTC",
        "timeframe": "1h",
        "indicators": ["sma"],
        "strategy_type": "crossover",
        "entry_conditions": ["buy_signal"],
        "exit_conditions": ["stop_loss", "take_profit"]
    }


@pytest.fixture
def sample_clarification_questions():
    """Provide sample clarification questions for testing."""
    return [
        "Which cryptocurrency would you like to trade? (e.g., BTC, ETH, ADA)",
        "What timeframe would you like to use for your strategy? (e.g., 1h, 4h, 1d)",
        "Which technical indicators would you like to use? (e.g., SMA, RSI, MACD)"
    ]


@pytest.fixture
def sample_rules_needed():
    """Provide sample rules needed for testing."""
    return [
        "sma_crossover_entry",
        "buy_signal_entry",
        "stop_loss_exit",
        "take_profit_exit"
    ]


@pytest.fixture
def sample_generated_rules():
    """Provide sample generated rules for testing."""
    return {
        "sma_crossover_entry": {
            "code": "def sma_crossover_entry(data, params):\n    return {'signal': 'buy', 'strength': 0.8}",
            "meta": {
                "rule_name": "sma_crossover_entry",
                "description": "SMA crossover entry signal",
                "parameters": {"lookback_period": 20},
                "dependencies": ["pandas", "numpy"]
            }
        }
    }


@pytest.fixture(autouse=True)
def setup_test_environment():
    """Set up test environment before each test."""
    # Use actual environment variables - don't override ENVIRONMENT, LOG_TO_FILE, LOG_TO_CLOUD, or LOGGING_LEVEL
    # Tests should use the environment as configured (dev in Docker)
    
    yield
    
    # Cleanup after test
    pass


# ============================================================================
# Database Fixtures
# ============================================================================

def get_test_db_name():
    """Get test database name from environment or default."""
    test_db_name = os.getenv("TEST_DB_NAME")
    if test_db_name:
        return test_db_name
    # Fallback: append _test to regular DB_NAME
    db_name = os.getenv("DB_NAME", "mangrove_db")
    return f"{db_name}_test"


def test_db_connect():
    """Create a psycopg2 connection to the test database.
    
    Auto-detects environment:
    - Inside Docker: uses DB_HOST as-is (typically "postgres")
    - Outside Docker (local tests): translates "postgres" to "localhost"
    
    Automatically creates test database and applies schema if it doesn't exist.
    """
    logger = get_structured_logger("tests.conftest.test_db_connect")
    
    host = os.getenv("DB_HOST", "localhost")
    port = os.getenv("DB_PORT", "5432")
    name = get_test_db_name()
    user = os.getenv("DB_USER", "postgres")
    password = os.getenv("DB_PASSWORD", "postgres")
    sslmode = os.getenv("DB_SSLMODE")
    
    # Auto-detect if we're running outside Docker
    # If DB_HOST is "postgres" but we're not in Docker, use "localhost"
    if host == "postgres" and not os.path.exists("/.dockerenv"):
        host = "localhost"

    conn_args = {
        "host": host,
        "port": port,
        "dbname": name,
        "user": user,
    }
    if password:
        conn_args["password"] = password
    if sslmode:
        conn_args["sslmode"] = sslmode

    # Try to connect to test database
    try:
        return psycopg2.connect(**conn_args)
    except psycopg2.OperationalError as e:
        # Database doesn't exist, create it
        if "does not exist" in str(e):
            logger.info(f"[TEST DB] Test database '{name}' not found. Creating it...")
            print(f"[TEST DB] Test database '{name}' not found. Creating it...")

            # Connect to postgres database to create test database
            admin_conn_args = conn_args.copy()
            admin_conn_args["dbname"] = "postgres"
            admin_conn = psycopg2.connect(**admin_conn_args)
            admin_conn.autocommit = True
            
            try:
                with admin_conn.cursor() as cur:
                    cur.execute(f"CREATE DATABASE {name}")
                logger.info(f"[TEST DB] Test database '{name}' created successfully")
                print(f"[TEST DB] Test database '{name}' created successfully")
            finally:
                admin_conn.close()
            
            # Connect to the new test database and apply schema
            test_conn = psycopg2.connect(**conn_args)
            
            # First, enable pgvector extension for vector support
            with test_conn.cursor() as cur:
                try:
                    cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
                    test_conn.commit()
                    logger.info("[TEST DB] pgvector extension enabled in test database")
                    print("[TEST DB] pgvector extension enabled in test database")
                except Exception as e:
                    logger.warning(f"[TEST DB] Could not enable pgvector extension: {e}")
                    print(f"[TEST DB] Could not enable pgvector extension: {e}")
                    test_conn.rollback()
            
            # Apply schema files in order
            schema_files = [
                "mangrove_schema.sql",
                "setup_vectordb.sql"
            ]
            
            base_path = os.path.join(
                os.path.dirname(os.path.dirname(__file__)),
                "scripts"
            )
            
            for schema_file in schema_files:
                schema_path = os.path.join(base_path, schema_file)
                
                if os.path.exists(schema_path):
                    logger.info(f"[TEST DB] Applying schema from {schema_file}...")
                    print(f"[TEST DB] Applying schema from {schema_file}...")
                    with open(schema_path, 'r') as f:
                        schema_sql = f.read()

                    with test_conn.cursor() as cur:
                        cur.execute(schema_sql)
                    test_conn.commit()
                    logger.info(f"[TEST DB] {schema_file} applied successfully")
                    print(f"[TEST DB] {schema_file} applied successfully")
                else:
                    logger.warning(f"[TEST DB] Schema file not found at {schema_path}")
                    print(f"[TEST DB] Schema file not found at {schema_path}")

            logger.info(f"[TEST CONN] {test_conn} created successfully.")
            print(f"[TEST CONN] {test_conn} created successfully.")
            return test_conn
        else:
            logger.error(f"[TEST CONN] Failed to connect to test database.")
            print(f"[TEST CONN] Failed to connect to test database.")
            raise


@pytest.fixture
def test_db_conn():
    """Provide a database connection to the test database.
    
    Only use this fixture in tests that need database access. Unit tests
    should mock database operations instead.
    """
    conn = test_db_connect()
    yield conn
    conn.rollback()
    conn.close()


@pytest.fixture
def db_transaction(test_db_conn):
    """Manage database transactions with savepoint rollback for tests that need it.
    
    Use this fixture explicitly in tests that require database transaction management.
    Example: def test_something(test_db_conn, db_transaction):
    """
    # Create a savepoint before the test
    cur = test_db_conn.cursor()
    cur.execute("SAVEPOINT test_start")
    cur.close()
    
    yield test_db_conn
    
    # Rollback to savepoint after test
    test_db_conn.rollback()


@pytest.fixture
def test_db():
    """Context manager for test database operations with automatic rollback."""
    @contextmanager
    def _db_context():
        conn = test_db_connect()
        cur = conn.cursor()
        try:
            cur.execute("BEGIN")
            yield conn
        finally:
            conn.rollback()
            cur.close()
            conn.close()
    
    return _db_context


@pytest.fixture(scope="session")
def seed_test_db():
    """Ensure test database has required seed data (org and user)."""
    conn = test_db_connect()
    cur = conn.cursor()
    
    try:
        # Default organization (UUID from mangrove_schema.sql)
        default_org_id = "00000000-0000-0000-0000-000000000001"
        cur.execute(
            """
            INSERT INTO organization (id, name, ria_flag)
            VALUES (%s, 'Mangrove Default Org', false)
            ON CONFLICT (id) DO UPDATE
            SET name = EXCLUDED.name,
                ria_flag = EXCLUDED.ria_flag,
                updated_at = now();
            """,
            (default_org_id,)
        )
        
        # Default user (UUID from mangrove_schema.sql)
        default_user_id = "00000000-0000-0000-0000-000000000002"
        cur.execute(
            """
            INSERT INTO user_tb (id, name, email, org_id)
            VALUES (%s, 'Mangrove Copilot User', 'copilot@mangrove.local', %s)
            ON CONFLICT (id) DO UPDATE
            SET name = EXCLUDED.name,
                email = EXCLUDED.email,
                org_id = EXCLUDED.org_id,
                updated_at = now();
            """,
            (default_user_id, default_org_id)
        )
        
        conn.commit()
    finally:
        cur.close()
        conn.close()


@pytest.fixture
def default_org(test_db_conn, seed_test_db):
    """Provide default organization data from test database."""
    cur = test_db_conn.cursor()
    try:
        cur.execute(
            "SELECT id, name FROM organization WHERE id = '00000000-0000-0000-0000-000000000001';"
        )
        row = cur.fetchone()
        if row:
            return {"id": row[0], "name": row[1]}
        raise ValueError("Default organization not found in test database")
    finally:
        cur.close()


@pytest.fixture
def default_user(test_db_conn, seed_test_db):
    """Provide default user data from test database."""
    cur = test_db_conn.cursor()
    try:
        cur.execute(
            """
            SELECT id, name, email, org_id
            FROM user_tb
            WHERE id = '00000000-0000-0000-0000-000000000002';
            """
        )
        row = cur.fetchone()
        if row:
            return {
                "id": row[0],
                "name": row[1],
                "email": row[2],
                "org_id": row[3],
            }
        raise ValueError("Default user not found in test database")
    finally:
        cur.close()


# ============================================================================
# Data Layer Fixtures
# ============================================================================

@pytest.fixture
def chat_data_layer(test_db_conn, monkeypatch):
    """Provide ChatDataLayer instance that uses test connection."""
    from MangroveApp.domains.ai_copilot.db import ChatDataLayer
    from MangroveApp.utils.utils import Utils
    
    # Create a wrapper connection that ignores close() calls
    class NonClosingConnection:
        def __init__(self, conn):
            self._conn = conn
        
        def __getattr__(self, name):
            # Intercept close() to do nothing
            if name == 'close':
                return lambda: None
            return getattr(self._conn, name)
    
    wrapped_conn = NonClosingConnection(test_db_conn)
    
    # Monkey-patch Utils.db_connect to return wrapped connection
    monkeypatch.setattr(Utils, 'db_connect', lambda: wrapped_conn)
    
    return ChatDataLayer()


@pytest.fixture
def sample_chat_data(default_org, default_user):
    """Provide sample chat data for tests."""
    import uuid
    return {
        "org_id": default_org["id"],
        "user_id": default_user["id"],
        "provider": "openai",
        "session_id": str(uuid.uuid4()),
        "thread_id": f"thread_test_{uuid.uuid4().hex[:8]}",
        "title": "Test Conversation",
        "working_context": {"test": "data", "nested": {"key": "value"}}
    }


@pytest.fixture(scope="function")
def clean_chats_table(test_db_conn, seed_test_db):
    """Clean chats table before and after each test."""
    try:
        test_db_conn.rollback()  # Clear any failed transactions
        cur = test_db_conn.cursor()
        cur.execute("TRUNCATE TABLE chats CASCADE")
        test_db_conn.commit()
        cur.close()
    except Exception:
        test_db_conn.rollback()
    
    yield
    
    # Cleanup after test
    try:
        test_db_conn.rollback()  # Clear any failed transactions
        cur = test_db_conn.cursor()
        cur.execute("TRUNCATE TABLE chats CASCADE")
        test_db_conn.commit()
        cur.close()
    except Exception:
        test_db_conn.rollback()


@pytest.fixture
def signal_data_layer(test_db_conn, monkeypatch):
    """Provide SignalDataLayer instance that uses test connection."""
    from MangroveApp.domains.indicators.db import SignalDataLayer
    from MangroveApp.utils.utils import Utils
    
    # Create a wrapper connection that ignores close() calls
    class NonClosingConnection:
        def __init__(self, conn):
            self._conn = conn
        
        def __getattr__(self, name):
            # Intercept close() to do nothing
            if name == 'close':
                return lambda: None
            return getattr(self._conn, name)
    
    wrapped_conn = NonClosingConnection(test_db_conn)
    
    # Monkey-patch Utils.db_connect to return wrapped connection
    monkeypatch.setattr(Utils, 'db_connect', lambda: wrapped_conn)
    
    return SignalDataLayer()


@pytest.fixture(scope="function")
def clean_signals_table(test_db_conn, seed_test_db):
    """Clean signals table before and after each test."""
    try:
        test_db_conn.rollback()  # Clear any failed transactions
        cur = test_db_conn.cursor()
        cur.execute("TRUNCATE TABLE signals CASCADE")
        test_db_conn.commit()
        cur.close()
    except Exception:
        test_db_conn.rollback()
    
    yield
    
    # Cleanup after test
    try:
        test_db_conn.rollback()  # Clear any failed transactions
        cur = test_db_conn.cursor()
        cur.execute("TRUNCATE TABLE signals CASCADE")
        test_db_conn.commit()
        cur.close()
    except Exception:
        test_db_conn.rollback()


@pytest.fixture(scope="function")
def clean_strategies_table():
    """Clean strategies table before and after each test."""
    # Connect to the same database that the Flask app uses
    import psycopg2
    host = os.getenv("DB_HOST", "localhost")
    port = os.getenv("DB_PORT", "5432")
    name = os.getenv("DB_NAME", "mangrove_db")  # Use main DB, not test DB
    user = os.getenv("DB_USER", "postgres")
    password = os.getenv("DB_PASSWORD", "postgres")

    # Auto-detect if we're running outside Docker
    if host == "postgres" and not os.path.exists("/.dockerenv"):
        host = "localhost"

    conn = psycopg2.connect(
        host=host, port=port, dbname=name, user=user, password=password
    )

    try:
        conn.rollback()  # Clear any failed transactions
        cur = conn.cursor()
        cur.execute("TRUNCATE TABLE strategy CASCADE")
        conn.commit()
        cur.close()
    except Exception:
        conn.rollback()

    yield

    # Cleanup after test
    try:
        conn.rollback()  # Clear any failed transactions
        cur = conn.cursor()
        cur.execute("TRUNCATE TABLE strategy CASCADE")
        conn.commit()
        cur.close()
    finally:
        conn.close()


# ============================================================================
# Flask Application Fixtures
# ============================================================================

@pytest.fixture
def test_app():
    """Provide Flask application instance for testing."""
    app = create_app()
    app.config['TESTING'] = True
    app.config['WTF_CSRF_ENABLED'] = False
    return app


@pytest.fixture
def test_client(test_app):
    """Provide Flask test client."""
    return test_app.test_client()


# ============================================================================
# Existing AI Copilot State Machine Fixtures (preserved)
# ============================================================================

