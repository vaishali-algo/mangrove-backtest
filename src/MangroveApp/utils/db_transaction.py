"""
Database Transaction Management

Provides a context manager for atomic database operations.
Automatically handles commit/rollback and connection management.

Usage:
    from MangroveApp.utils.db_transaction import DatabaseTransaction
    
    # Automatic commit on success, rollback on exception
    with DatabaseTransaction() as conn:
        cur = conn.cursor()
        cur.execute("INSERT INTO table1 ...")
        cur.execute("UPDATE table2 ...")
        # Both operations commit together
"""

from typing import Optional
import psycopg2

from MangroveApp.utils.utils import Utils
from MangroveApp.utils.structured_logger import get_structured_logger

logger = get_structured_logger(__name__)


class DatabaseTransaction:
    """
    Context manager for database transactions.
    
    Provides atomic database operations with automatic commit/rollback.
    Uses Utils.db_connect() for connection management and error handling.
    
    Example:
        with DatabaseTransaction() as conn:
            cur = conn.cursor()
            cur.execute("INSERT ...")
            cur.execute("UPDATE ...")
            # Auto-commit on success
            
        # If exception occurs, auto-rollback
    """
    
    def __init__(self):
        """Initialize transaction manager."""
        self.conn: Optional[psycopg2.extensions.connection] = None
        self._committed = False
    
    def __enter__(self) -> psycopg2.extensions.connection:
        """
        Enter transaction context.
        
        Returns:
            Database connection with transaction started
        """
        self.conn = Utils.db_connect()
        logger.debug("Transaction started")
        return self.conn
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """
        Exit transaction context.
        
        Commits if no exception occurred, rolls back otherwise.
        Always closes the connection.
        
        Args:
            exc_type: Exception type if exception occurred
            exc_val: Exception value if exception occurred
            exc_tb: Exception traceback if exception occurred
            
        Returns:
            False to propagate exceptions
        """
        if self.conn is None:
            return False
        
        try:
            if exc_type is None:
                # No exception - commit
                self.conn.commit()
                self._committed = True
                logger.debug("Transaction committed")
            else:
                # Exception occurred - rollback
                self.conn.rollback()
                logger.debug(f"Transaction rolled back due to {exc_type.__name__}")
        except Exception as e:
            logger.error(f"Error during transaction cleanup: {e}")
            # Try to rollback on cleanup error
            try:
                self.conn.rollback()
            except Exception:
                pass
        finally:
            self.conn.close()
            logger.debug("Transaction connection closed")
        
        # Return False to propagate the original exception
        return False

