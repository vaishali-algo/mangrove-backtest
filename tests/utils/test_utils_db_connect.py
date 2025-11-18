"""
Tests for Utils.db_connect() with retry logic and error handling.

Tests the enhanced database connection method with retry logic,
exponential backoff, and proper exception mapping.
"""

import pytest
import os
import psycopg2
from unittest.mock import Mock, patch, MagicMock
from MangroveApp.utils.utils import Utils
from MangroveApp.utils.db_exceptions import ConnectionError


@pytest.mark.fast
class TestDbConnectRetryLogic:
    """Test retry logic in Utils.db_connect()."""
    
    @patch('MangroveApp.utils.utils.psycopg2.connect')
    @patch('time.sleep')  # Mock sleep to speed up tests
    def test_connection_succeeds_first_try(self, mock_sleep, mock_connect):
        """Test successful connection on first attempt."""
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = (1,)
        mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
        mock_connect.return_value = mock_conn
        
        conn = Utils.db_connect()
        
        assert conn is mock_conn
        assert mock_connect.call_count == 1
        assert mock_sleep.call_count == 0  # No retries needed
    
    @patch('MangroveApp.utils.utils.psycopg2.connect')
    @patch('time.sleep')
    def test_connection_retry_on_operational_error(self, mock_sleep, mock_connect):
        """Test connection retries on transient OperationalError."""
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = (1,)
        mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
        
        # Fail twice, then succeed
        mock_connect.side_effect = [
            psycopg2.OperationalError("connection timeout"),
            psycopg2.OperationalError("connection timeout"),
            mock_conn
        ]
        
        conn = Utils.db_connect(max_retries=3, retry_delay=0.1)
        
        assert conn is mock_conn
        assert mock_connect.call_count == 3
        assert mock_sleep.call_count == 2  # Slept between retries
    
    @patch('MangroveApp.utils.utils.psycopg2.connect')
    @patch('time.sleep')
    def test_exponential_backoff(self, mock_sleep, mock_connect):
        """Test exponential backoff between retries."""
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = (1,)
        mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
        
        mock_connect.side_effect = [
            psycopg2.OperationalError("timeout"),
            psycopg2.OperationalError("timeout"),
            mock_conn
        ]
        
        Utils.db_connect(max_retries=3, retry_delay=1.0)
        
        # Check sleep was called with exponential backoff
        # First retry: 1.0 * (2^0) = 1.0
        # Second retry: 1.0 * (2^1) = 2.0
        sleep_calls = [call[0][0] for call in mock_sleep.call_args_list]
        assert sleep_calls[0] == 1.0
        assert sleep_calls[1] == 2.0
    
    @patch('MangroveApp.utils.utils.psycopg2.connect')
    def test_no_retry_on_authentication_error(self, mock_connect):
        """Test no retry on authentication/authorization errors."""
        mock_connect.side_effect = psycopg2.OperationalError("password authentication failed")
        
        with pytest.raises(ConnectionError) as exc_info:
            Utils.db_connect(max_retries=3)
        
        # Should only try once
        assert mock_connect.call_count == 1
        assert "connecting to database" in str(exc_info.value)
    
    @patch('MangroveApp.utils.utils.psycopg2.connect')
    @patch('time.sleep')
    def test_all_retries_exhausted(self, mock_sleep, mock_connect):
        """Test exception raised after all retries exhausted."""
        mock_connect.side_effect = psycopg2.OperationalError("connection refused")
        
        with pytest.raises(ConnectionError) as exc_info:
            Utils.db_connect(max_retries=3)
        
        assert mock_connect.call_count == 3
        assert "after 3 attempts" in str(exc_info.value)
    
    @patch('MangroveApp.utils.utils.psycopg2.connect')
    def test_non_operational_error_no_retry(self, mock_connect):
        """Test non-operational errors are not retried."""
        mock_connect.side_effect = psycopg2.ProgrammingError("database does not exist")
        
        with pytest.raises(Exception):
            Utils.db_connect(max_retries=3)
        
        # Should only try once
        assert mock_connect.call_count == 1


@pytest.mark.fast
class TestDbConnectValidation:
    """Test connection validation in Utils.db_connect()."""
    
    @patch('MangroveApp.utils.utils.psycopg2.connect')
    def test_connection_validated_with_query(self, mock_connect):
        """Test connection is validated with SELECT 1 query."""
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = (1,)
        mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
        mock_connect.return_value = mock_conn
        
        Utils.db_connect()
        
        # Check that SELECT 1 was executed
        mock_cursor.execute.assert_called_once_with("SELECT 1")
        mock_cursor.fetchone.assert_called_once()
    
    @patch('MangroveApp.utils.utils.psycopg2.connect')
    def test_validation_failure_closes_connection(self, mock_connect):
        """Test connection is closed if validation fails."""
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.execute.side_effect = psycopg2.OperationalError("validation failed")
        mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
        mock_connect.return_value = mock_conn
        
        with pytest.raises(Exception):
            Utils.db_connect(max_retries=1)
        
        # Connection should be closed
        mock_conn.close.assert_called()


@pytest.mark.fast
class TestDbConnectEnvironmentVariables:
    """Test environment variable handling in Utils.db_connect()."""
    
    def test_missing_required_env_vars(self):
        """Test error raised when required env vars are missing."""
        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(ValueError) as exc_info:
                Utils.db_connect()
            
            assert "Missing required database environment variables" in str(exc_info.value)
    
    def test_missing_db_host(self):
        """Test error when DB_HOST is missing."""
        with patch.dict(os.environ, {"DB_NAME": "test_db", "DB_USER": "test_user"}, clear=True):
            with pytest.raises(ValueError) as exc_info:
                Utils.db_connect()
            
            assert "DB_HOST" in str(exc_info.value)
    
    def test_missing_db_name(self):
        """Test error when DB_NAME is missing."""
        with patch.dict(os.environ, {"DB_HOST": "localhost", "DB_USER": "test_user"}, clear=True):
            with pytest.raises(ValueError) as exc_info:
                Utils.db_connect()
            
            assert "DB_NAME" in str(exc_info.value)
    
    def test_missing_db_user(self):
        """Test error when DB_USER is missing."""
        with patch.dict(os.environ, {"DB_HOST": "localhost", "DB_NAME": "test_db"}, clear=True):
            with pytest.raises(ValueError) as exc_info:
                Utils.db_connect()
            
            assert "DB_USER" in str(exc_info.value)
    
    @patch('MangroveApp.utils.utils.psycopg2.connect')
    def test_optional_password(self, mock_connect):
        """Test password is optional."""
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = (1,)
        mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
        mock_connect.return_value = mock_conn
        
        with patch.dict(os.environ, {
            "DB_HOST": "localhost",
            "DB_NAME": "test_db",
            "DB_USER": "test_user"
        }, clear=True):
            Utils.db_connect()
        
        # Check password not in connect args
        conn_args = mock_connect.call_args[1]
        assert "password" not in conn_args
    
    @patch('MangroveApp.utils.utils.psycopg2.connect')
    def test_optional_sslmode(self, mock_connect):
        """Test sslmode is optional."""
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = (1,)
        mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
        mock_connect.return_value = mock_conn
        
        with patch.dict(os.environ, {
            "DB_HOST": "localhost",
            "DB_NAME": "test_db",
            "DB_USER": "test_user"
        }, clear=True):
            Utils.db_connect()
        
        # Check sslmode not in connect args
        conn_args = mock_connect.call_args[1]
        assert "sslmode" not in conn_args
    
    @patch('MangroveApp.utils.utils.psycopg2.connect')
    def test_default_port(self, mock_connect):
        """Test default port is 5432."""
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = (1,)
        mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
        mock_connect.return_value = mock_conn
        
        with patch.dict(os.environ, {
            "DB_HOST": "localhost",
            "DB_NAME": "test_db",
            "DB_USER": "test_user"
        }, clear=True):
            Utils.db_connect()
        
        conn_args = mock_connect.call_args[1]
        assert conn_args["port"] == "5432"


# Note: Integration tests for Utils.db_connect() are covered by the data layer tests
# (test_data_layer.py) which use the real database connection through conftest.py fixtures.
# Those tests provide comprehensive coverage of real database interactions.

