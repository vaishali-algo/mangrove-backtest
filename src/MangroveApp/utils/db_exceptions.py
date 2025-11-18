"""
Database-specific exceptions for MangroveApp.

This module provides a hierarchy of database exceptions that wrap psycopg2 errors
and provide more context-specific error handling. These exceptions integrate with
the standard error handling framework in error_handler.py.
"""

import psycopg2
from typing import Optional


class DatabaseError(Exception):
    """
    Base exception for all database-related errors.
    
    This is the parent class for all database-specific exceptions and provides
    a common interface for handling database errors across the application.
    """
    
    def __init__(self, message: str, original_error: Optional[Exception] = None):
        """
        Initialize database error.
        
        Args:
            message: Human-readable error message
            original_error: The original exception that caused this error
        """
        super().__init__(message)
        self.message = message
        self.original_error = original_error
    
    def __str__(self):
        if self.original_error:
            return f"{self.message} (Original error: {str(self.original_error)})"
        return self.message


class ConnectionError(DatabaseError):
    """
    Database connection failed.
    
    Raised when unable to establish or maintain a connection to the database.
    This could be due to network issues, incorrect credentials, or database
    unavailability.
    """
    pass


class IntegrityError(DatabaseError):
    """
    Database integrity constraint violated.
    
    Raised when a database operation violates an integrity constraint such as:
    - Foreign key constraints
    - Unique constraints
    - Check constraints
    - Not null constraints
    """
    pass


class QueryError(DatabaseError):
    """
    Database query execution failed.
    
    Raised when a query fails due to syntax errors, invalid table/column names,
    or other query-related issues.
    """
    pass


class TransactionError(DatabaseError):
    """
    Database transaction failed.
    
    Raised when a transaction cannot be committed or rolled back properly.
    """
    pass


class NotFoundError(DatabaseError):
    """
    Requested database record not found.
    
    Raised when a query for a specific record returns no results.
    """
    pass


class DuplicateError(IntegrityError):
    """
    Duplicate record detected.
    
    Raised when attempting to insert a record that would violate a unique
    constraint.
    """
    pass


def map_psycopg2_exception(exc: Exception, context: str = "") -> DatabaseError:
    """
    Map psycopg2 exceptions to MangroveApp database exceptions.
    
    This function provides a consistent way to convert low-level psycopg2 exceptions
    into more meaningful, application-specific exceptions that can be handled
    appropriately by the service layer.
    
    Args:
        exc: The original psycopg2 exception
        context: Additional context about what operation was being performed
    
    Returns:
        Appropriate DatabaseError subclass
        
    Example:
        try:
            conn = psycopg2.connect(...)
        except psycopg2.OperationalError as e:
            raise map_psycopg2_exception(e, "connecting to database")
    """
    context_prefix = f"{context}: " if context else ""
    
    # Connection errors
    if isinstance(exc, psycopg2.OperationalError):
        return ConnectionError(
            f"{context_prefix}Database connection failed",
            original_error=exc
        )
    
    # Integrity constraint violations
    if isinstance(exc, psycopg2.IntegrityError):
        error_msg = str(exc)
        
        # Foreign key violation
        if "foreign key" in error_msg.lower():
            return IntegrityError(
                f"{context_prefix}Foreign key constraint violated",
                original_error=exc
            )
        
        # Unique constraint violation
        if "unique" in error_msg.lower() or "duplicate" in error_msg.lower():
            return DuplicateError(
                f"{context_prefix}Duplicate record detected",
                original_error=exc
            )
        
        # Check constraint violation
        if "check" in error_msg.lower():
            return IntegrityError(
                f"{context_prefix}Check constraint violated",
                original_error=exc
            )
        
        # Not null constraint
        if "not null" in error_msg.lower() or "null value" in error_msg.lower():
            return IntegrityError(
                f"{context_prefix}Required field cannot be null",
                original_error=exc
            )
        
        # Generic integrity error
        return IntegrityError(
            f"{context_prefix}Database integrity constraint violated",
            original_error=exc
        )
    
    # Query/programming errors
    if isinstance(exc, psycopg2.ProgrammingError):
        return QueryError(
            f"{context_prefix}Invalid query or database object",
            original_error=exc
        )
    
    # Data errors
    if isinstance(exc, psycopg2.DataError):
        return QueryError(
            f"{context_prefix}Invalid data for database operation",
            original_error=exc
        )
    
    # Transaction errors
    if isinstance(exc, psycopg2.InternalError):
        return TransactionError(
            f"{context_prefix}Database transaction error",
            original_error=exc
        )
    
    # Fallback for other psycopg2 errors
    if isinstance(exc, psycopg2.Error):
        return DatabaseError(
            f"{context_prefix}Database error: {str(exc)}",
            original_error=exc
        )
    
    # Not a psycopg2 error, wrap it anyway
    return DatabaseError(
        f"{context_prefix}Unexpected error: {str(exc)}",
        original_error=exc
    )

