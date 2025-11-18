"""
Tests for database exception mapping and handling.

Tests the db_exceptions module which provides MangroveApp-specific database
exceptions and mapping from psycopg2 exceptions.
"""

import pytest
import psycopg2
from MangroveApp.utils.db_exceptions import (
    DatabaseError,
    ConnectionError,
    IntegrityError,
    QueryError,
    TransactionError,
    NotFoundError,
    DuplicateError,
    map_psycopg2_exception
)


@pytest.mark.fast
class TestDatabaseExceptions:
    """Test database exception classes."""
    
    def test_database_error_basic(self):
        """Test basic DatabaseError creation."""
        error = DatabaseError("Test error")
        assert str(error) == "Test error"
        assert error.message == "Test error"
        assert error.original_error is None
    
    def test_database_error_with_original(self):
        """Test DatabaseError with original exception."""
        original = ValueError("Original error")
        error = DatabaseError("Wrapped error", original_error=original)
        assert "Wrapped error" in str(error)
        assert "Original error" in str(error)
        assert error.original_error is original
    
    def test_connection_error(self):
        """Test ConnectionError inherits from DatabaseError."""
        error = ConnectionError("Connection failed")
        assert isinstance(error, DatabaseError)
        assert str(error) == "Connection failed"
    
    def test_integrity_error(self):
        """Test IntegrityError inherits from DatabaseError."""
        error = IntegrityError("Constraint violated")
        assert isinstance(error, DatabaseError)
        assert str(error) == "Constraint violated"
    
    def test_duplicate_error(self):
        """Test DuplicateError inherits from IntegrityError."""
        error = DuplicateError("Duplicate key")
        assert isinstance(error, IntegrityError)
        assert isinstance(error, DatabaseError)
    
    def test_query_error(self):
        """Test QueryError inherits from DatabaseError."""
        error = QueryError("Invalid query")
        assert isinstance(error, DatabaseError)
    
    def test_transaction_error(self):
        """Test TransactionError inherits from DatabaseError."""
        error = TransactionError("Transaction failed")
        assert isinstance(error, DatabaseError)
    
    def test_not_found_error(self):
        """Test NotFoundError inherits from DatabaseError."""
        error = NotFoundError("Record not found")
        assert isinstance(error, DatabaseError)


@pytest.mark.fast
class TestPsycopg2ExceptionMapping:
    """Test mapping of psycopg2 exceptions to MangroveApp exceptions."""
    
    def test_map_operational_error(self):
        """Test OperationalError maps to ConnectionError."""
        pg_error = psycopg2.OperationalError("Connection refused")
        mapped = map_psycopg2_exception(pg_error)
        
        assert isinstance(mapped, ConnectionError)
        assert "connection failed" in str(mapped).lower()
        assert mapped.original_error is pg_error
    
    def test_map_operational_error_with_context(self):
        """Test OperationalError mapping includes context."""
        pg_error = psycopg2.OperationalError("Connection refused")
        mapped = map_psycopg2_exception(pg_error, "starting transaction")
        
        assert isinstance(mapped, ConnectionError)
        assert "starting transaction" in str(mapped)
    
    def test_map_integrity_error_foreign_key(self):
        """Test IntegrityError with foreign key violation."""
        pg_error = psycopg2.IntegrityError('Foreign key constraint "fk_user" violated')
        mapped = map_psycopg2_exception(pg_error)
        
        assert isinstance(mapped, IntegrityError)
        assert "foreign key" in str(mapped).lower()
    
    def test_map_integrity_error_unique(self):
        """Test IntegrityError with unique constraint violation maps to DuplicateError."""
        pg_error = psycopg2.IntegrityError('duplicate key value violates unique constraint "users_email_key"')
        mapped = map_psycopg2_exception(pg_error)
        
        assert isinstance(mapped, DuplicateError)
        assert "duplicate" in str(mapped).lower()
    
    def test_map_integrity_error_not_null(self):
        """Test IntegrityError with not-null constraint violation."""
        pg_error = psycopg2.IntegrityError('null value in column "email" violates not-null constraint')
        mapped = map_psycopg2_exception(pg_error)
        
        assert isinstance(mapped, IntegrityError)
        assert "null" in str(mapped).lower()
    
    def test_map_integrity_error_check_constraint(self):
        """Test IntegrityError with check constraint violation."""
        pg_error = psycopg2.IntegrityError('new row violates check constraint "check_age_positive"')
        mapped = map_psycopg2_exception(pg_error)
        
        assert isinstance(mapped, IntegrityError)
        assert "check constraint" in str(mapped).lower()
    
    def test_map_programming_error(self):
        """Test ProgrammingError maps to QueryError."""
        pg_error = psycopg2.ProgrammingError('relation "nonexistent_table" does not exist')
        mapped = map_psycopg2_exception(pg_error)
        
        assert isinstance(mapped, QueryError)
        assert "invalid query" in str(mapped).lower()
    
    def test_map_data_error(self):
        """Test DataError maps to QueryError."""
        pg_error = psycopg2.DataError('invalid input syntax for type integer: "abc"')
        mapped = map_psycopg2_exception(pg_error)
        
        assert isinstance(mapped, QueryError)
        assert "invalid data" in str(mapped).lower()
    
    def test_map_internal_error(self):
        """Test InternalError maps to TransactionError."""
        pg_error = psycopg2.InternalError('current transaction is aborted')
        mapped = map_psycopg2_exception(pg_error)
        
        assert isinstance(mapped, TransactionError)
        assert "transaction error" in str(mapped).lower()
    
    def test_map_generic_psycopg2_error(self):
        """Test generic psycopg2.Error maps to DatabaseError."""
        pg_error = psycopg2.Error('generic database error')
        mapped = map_psycopg2_exception(pg_error)
        
        assert isinstance(mapped, DatabaseError)
        assert "database error" in str(mapped).lower()
    
    def test_map_non_psycopg2_exception(self):
        """Test non-psycopg2 exceptions are wrapped in DatabaseError."""
        regular_error = ValueError("not a database error")
        mapped = map_psycopg2_exception(regular_error)
        
        assert isinstance(mapped, DatabaseError)
        assert "unexpected error" in str(mapped).lower()
        assert mapped.original_error is regular_error


@pytest.mark.fast
class TestExceptionContext:
    """Test that context information is properly included in exceptions."""
    
    def test_context_in_error_message(self):
        """Test context is included in error message."""
        pg_error = psycopg2.OperationalError("Connection failed")
        mapped = map_psycopg2_exception(pg_error, "fetching user data")
        
        assert "fetching user data" in str(mapped)
    
    def test_no_context_works(self):
        """Test mapping works without context."""
        pg_error = psycopg2.OperationalError("Connection failed")
        mapped = map_psycopg2_exception(pg_error)
        
        assert isinstance(mapped, ConnectionError)
        assert "fetching user data" not in str(mapped)
    
    def test_original_error_preserved(self):
        """Test original error is always preserved."""
        pg_error = psycopg2.ProgrammingError("syntax error at or near SELECT")
        mapped = map_psycopg2_exception(pg_error, "executing query")
        
        assert mapped.original_error is pg_error
        assert isinstance(mapped.original_error, psycopg2.ProgrammingError)


@pytest.mark.fast
class TestExceptionHierarchy:
    """Test the exception hierarchy is correctly structured."""
    
    def test_all_inherit_from_database_error(self):
        """Test all custom exceptions inherit from DatabaseError."""
        exceptions = [
            ConnectionError("test"),
            IntegrityError("test"),
            QueryError("test"),
            TransactionError("test"),
            NotFoundError("test"),
            DuplicateError("test")
        ]
        
        for exc in exceptions:
            assert isinstance(exc, DatabaseError)
    
    def test_duplicate_error_hierarchy(self):
        """Test DuplicateError inherits from IntegrityError and DatabaseError."""
        error = DuplicateError("test")
        assert isinstance(error, DuplicateError)
        assert isinstance(error, IntegrityError)
        assert isinstance(error, DatabaseError)
    
    def test_can_catch_with_base_class(self):
        """Test exceptions can be caught with DatabaseError."""
        try:
            raise IntegrityError("constraint violated")
        except DatabaseError as e:
            assert isinstance(e, IntegrityError)
    
    def test_can_catch_specific_exception(self):
        """Test specific exceptions can be caught directly."""
        try:
            raise DuplicateError("duplicate key")
        except DuplicateError as e:
            assert "duplicate" in str(e).lower()
        except IntegrityError:
            pytest.fail("Should have caught DuplicateError specifically")

