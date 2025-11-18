"""
Tests for DatabaseTransaction context manager.

Verifies transaction commit/rollback behavior and connection management.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from MangroveApp.utils.db_transaction import DatabaseTransaction


@pytest.mark.fast
class TestDatabaseTransaction:
    """Test DatabaseTransaction context manager."""
    
    def test_transaction_commits_on_success(self):
        """Test that transaction commits when no exception occurs."""
        mock_conn = Mock()
        
        with patch('MangroveApp.utils.db_transaction.Utils.db_connect', return_value=mock_conn):
            with DatabaseTransaction() as conn:
                assert conn == mock_conn
                # Simulate successful operations
                pass
        
        # Verify commit was called
        mock_conn.commit.assert_called_once()
        mock_conn.rollback.assert_not_called()
        mock_conn.close.assert_called_once()
    
    def test_transaction_rolls_back_on_exception(self):
        """Test that transaction rolls back when exception occurs."""
        mock_conn = Mock()
        
        with patch('MangroveApp.utils.db_transaction.Utils.db_connect', return_value=mock_conn):
            with pytest.raises(ValueError):
                with DatabaseTransaction() as conn:
                    assert conn == mock_conn
                    raise ValueError("Test error")
        
        # Verify rollback was called, not commit
        mock_conn.rollback.assert_called_once()
        mock_conn.commit.assert_not_called()
        mock_conn.close.assert_called_once()
    
    def test_transaction_closes_connection_always(self):
        """Test that connection is closed even if commit/rollback fails."""
        mock_conn = Mock()
        mock_conn.commit.side_effect = Exception("Commit failed")
        
        with patch('MangroveApp.utils.db_transaction.Utils.db_connect', return_value=mock_conn):
            with DatabaseTransaction() as conn:
                pass
        
        # Connection should still be closed
        mock_conn.close.assert_called_once()
    
    def test_transaction_returns_connection(self):
        """Test that __enter__ returns the database connection."""
        mock_conn = Mock()
        
        with patch('MangroveApp.utils.db_transaction.Utils.db_connect', return_value=mock_conn):
            with DatabaseTransaction() as conn:
                assert conn is mock_conn
    
    def test_transaction_handles_none_connection(self):
        """Test that transaction handles None connection gracefully."""
        with patch('MangroveApp.utils.db_transaction.Utils.db_connect', return_value=None):
            with DatabaseTransaction() as conn:
                assert conn is None
        
        # Should not raise exception
    
    def test_transaction_propagates_exception(self):
        """Test that exceptions are propagated after rollback."""
        mock_conn = Mock()
        
        with patch('MangroveApp.utils.db_transaction.Utils.db_connect', return_value=mock_conn):
            with pytest.raises(RuntimeError, match="Test exception"):
                with DatabaseTransaction() as conn:
                    raise RuntimeError("Test exception")
        
        # Exception should have been propagated
        mock_conn.rollback.assert_called_once()
    
    def test_transaction_uses_utils_db_connect(self):
        """Test that transaction uses Utils.db_connect for connection."""
        mock_conn = Mock()
        
        with patch('MangroveApp.utils.db_transaction.Utils.db_connect', return_value=mock_conn) as mock_db_connect:
            with DatabaseTransaction() as conn:
                pass
            
            # Verify Utils.db_connect was called
            mock_db_connect.assert_called_once()

