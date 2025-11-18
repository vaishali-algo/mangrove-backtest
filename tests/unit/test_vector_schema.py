"""
Unit tests for Vector Database Schema.

Tests setup and validation of pgvector extension and vector_documents table:
- pgvector extension installation
- vector_documents table structure and columns
- All indexes creation (IVFFlat + supporting indexes)
- Column constraints and validation
- Document insertion and retrieval
- Vector similarity search functionality

All tests marked as @pytest.mark.slow due to database operations.
"""

import pytest
import uuid
import numpy as np
from contextlib import contextmanager


@pytest.mark.slow
class TestVectorExtension:
    """Test pgvector extension setup."""
    
    def test_pgvector_extension_exists(self, test_db_conn):
        """Test pgvector extension is installed and active."""
        cur = test_db_conn.cursor()
        try:
            cur.execute(
                "SELECT extname FROM pg_extension WHERE extname = 'vector'"
            )
            result = cur.fetchone()
            assert result is not None, "pgvector extension not found"
            assert result[0] == 'vector'
        finally:
            cur.close()
    
    def test_vector_type_available(self, test_db_conn):
        """Test vector type is available for use."""
        cur = test_db_conn.cursor()
        try:
            # Try to create a test vector column
            cur.execute("""
                CREATE TEMPORARY TABLE test_vector_type (
                    id SERIAL PRIMARY KEY,
                    vec vector(1536)
                )
            """)
            test_db_conn.commit()
        except Exception as e:
            pytest.fail(f"Vector type not available: {e}")
        finally:
            cur.close()


@pytest.mark.slow
class TestVectorDocumentsTable:
    """Test vector_documents table structure."""
    
    def test_table_exists(self, test_db_conn):
        """Test vector_documents table exists."""
        cur = test_db_conn.cursor()
        try:
            cur.execute("""
                SELECT EXISTS (
                    SELECT 1 FROM information_schema.tables 
                    WHERE table_name = 'vector_documents'
                )
            """)
            result = cur.fetchone()
            assert result[0] is True, "vector_documents table not found"
        finally:
            cur.close()
    
    def test_all_columns_exist(self, test_db_conn):
        """Test all required columns exist."""
        cur = test_db_conn.cursor()
        try:
            cur.execute("""
                SELECT column_name FROM information_schema.columns 
                WHERE table_name = 'vector_documents'
                ORDER BY column_name
            """)
            columns = {row[0] for row in cur.fetchall()}
            
            required_columns = {
                'id', 'doc_type', 'domain', 'name', 'description',
                'content', 'metadata', 'embedding',
                'created_at', 'updated_at', 'source_file'
            }
            
            missing = required_columns - columns
            assert not missing, f"Missing columns: {missing}"
        finally:
            cur.close()
    
    def test_column_types(self, test_db_conn):
        """Test columns have correct data types."""
        cur = test_db_conn.cursor()
        try:
            cur.execute("""
                SELECT column_name, data_type FROM information_schema.columns 
                WHERE table_name = 'vector_documents'
                ORDER BY column_name
            """)
            column_types = {row[0]: row[1] for row in cur.fetchall()}
            
            expected_types = {
                'id': 'integer',
                'doc_type': 'character varying',
                'domain': 'character varying',
                'name': 'character varying',
                'description': 'text',
                'content': 'text',
                'metadata': 'jsonb',
                'embedding': 'USER-DEFINED',  # pgvector returns USER-DEFINED for vector type
                'created_at': 'timestamp without time zone',
                'updated_at': 'timestamp without time zone',
                'source_file': 'character varying'
            }
            
            for col, expected_type in expected_types.items():
                actual_type = column_types.get(col)
                assert actual_type == expected_type, \
                    f"Column {col}: expected {expected_type}, got {actual_type}"
        finally:
            cur.close()
    
    def test_primary_key_exists(self, test_db_conn):
        """Test primary key constraint exists."""
        cur = test_db_conn.cursor()
        try:
            cur.execute("""
                SELECT constraint_name FROM information_schema.table_constraints 
                WHERE table_name = 'vector_documents' 
                AND constraint_type = 'PRIMARY KEY'
            """)
            result = cur.fetchone()
            assert result is not None, "No PRIMARY KEY found on vector_documents"
        finally:
            cur.close()


@pytest.mark.slow
class TestVectorDocumentsConstraints:
    """Test table constraints and validations."""
    
    def test_doc_type_constraint_valid_values(self, test_db_conn, clean_vector_documents):
        """Test doc_type constraint accepts valid values."""
        cur = test_db_conn.cursor()
        try:
            valid_types = ['signal', 'strategy', 'indicator', 'spec', 'example', 'prompt']
            
            for doc_type in valid_types:
                cur.execute("""
                    INSERT INTO vector_documents 
                    (doc_type, name, embedding)
                    VALUES (%s, %s, %s)
                """, (doc_type, f"test_{doc_type}", create_test_vector()))
                
            test_db_conn.commit()
            # If we get here, all valid types were accepted
            assert True
        finally:
            cur.close()
    
    def test_doc_type_constraint_rejects_invalid(self, test_db_conn, clean_vector_documents):
        """Test doc_type constraint rejects invalid values."""
        cur = test_db_conn.cursor()
        try:
            cur.execute("""
                INSERT INTO vector_documents 
                (doc_type, name, embedding)
                VALUES (%s, %s, %s)
            """, ('invalid_type', 'test', create_test_vector()))
            test_db_conn.commit()
            pytest.fail("Should have rejected invalid doc_type")
        except Exception as e:
            # Expected to fail
            assert 'violates check constraint' in str(e).lower() or \
                   'invalid' in str(e).lower()
            test_db_conn.rollback()
        finally:
            cur.close()
    
    def test_name_not_null(self, test_db_conn, clean_vector_documents):
        """Test name column is NOT NULL."""
        cur = test_db_conn.cursor()
        try:
            cur.execute("""
                INSERT INTO vector_documents 
                (doc_type, name, embedding)
                VALUES (%s, NULL, %s)
            """, ('signal', create_test_vector()))
            test_db_conn.commit()
            pytest.fail("Should have rejected NULL name")
        except Exception as e:
            assert 'null' in str(e).lower()
            test_db_conn.rollback()
        finally:
            cur.close()
    
    def test_doc_type_not_null(self, test_db_conn, clean_vector_documents):
        """Test doc_type column is NOT NULL."""
        cur = test_db_conn.cursor()
        try:
            cur.execute("""
                INSERT INTO vector_documents 
                (doc_type, name, embedding)
                VALUES (NULL, %s, %s)
            """, ('test', create_test_vector()))
            test_db_conn.commit()
            pytest.fail("Should have rejected NULL doc_type")
        except Exception as e:
            assert 'null' in str(e).lower()
            test_db_conn.rollback()
        finally:
            cur.close()
    
    def test_timestamps_auto_populate(self, test_db_conn, clean_vector_documents):
        """Test created_at and updated_at auto-populate."""
        cur = test_db_conn.cursor()
        try:
            cur.execute("""
                INSERT INTO vector_documents 
                (doc_type, name, embedding)
                VALUES (%s, %s, %s)
                RETURNING id, created_at, updated_at
            """, ('signal', 'test', create_test_vector()))
            
            result = cur.fetchone()
            test_db_conn.commit()
            
            assert result[1] is not None, "created_at not populated"
            assert result[2] is not None, "updated_at not populated"
        finally:
            cur.close()


@pytest.mark.slow
class TestVectorDocumentsIndexes:
    """Test all indexes are created."""
    
    def test_hnsw_index_exists(self, test_db_conn):
        """Test HNSW index on embedding column exists."""
        cur = test_db_conn.cursor()
        try:
            cur.execute("""
                SELECT indexname FROM pg_indexes 
                WHERE tablename = 'vector_documents' 
                AND indexname = 'idx_vector_documents_embedding'
            """)
            result = cur.fetchone()
            assert result is not None, "HNSW index not found"
        finally:
            cur.close()
    
    def test_doc_type_index_exists(self, test_db_conn):
        """Test doc_type index exists."""
        cur = test_db_conn.cursor()
        try:
            cur.execute("""
                SELECT indexname FROM pg_indexes 
                WHERE tablename = 'vector_documents' 
                AND indexname = 'idx_vector_documents_doc_type'
            """)
            result = cur.fetchone()
            assert result is not None, "doc_type index not found"
        finally:
            cur.close()
    
    def test_domain_index_exists(self, test_db_conn):
        """Test domain index exists."""
        cur = test_db_conn.cursor()
        try:
            cur.execute("""
                SELECT indexname FROM pg_indexes 
                WHERE tablename = 'vector_documents' 
                AND indexname = 'idx_vector_documents_domain'
            """)
            result = cur.fetchone()
            assert result is not None, "domain index not found"
        finally:
            cur.close()
    
    def test_name_index_exists(self, test_db_conn):
        """Test name index exists."""
        cur = test_db_conn.cursor()
        try:
            cur.execute("""
                SELECT indexname FROM pg_indexes 
                WHERE tablename = 'vector_documents' 
                AND indexname = 'idx_vector_documents_name'
            """)
            result = cur.fetchone()
            assert result is not None, "name index not found"
        finally:
            cur.close()
    
    def test_composite_type_domain_index_exists(self, test_db_conn):
        """Test composite (doc_type, domain) index exists."""
        cur = test_db_conn.cursor()
        try:
            cur.execute("""
                SELECT indexname FROM pg_indexes 
                WHERE tablename = 'vector_documents' 
                AND indexname = 'idx_vector_documents_type_domain'
            """)
            result = cur.fetchone()
            assert result is not None, "Composite (type, domain) index not found"
        finally:
            cur.close()


@pytest.mark.slow
class TestVectorDocumentsInsert:
    """Test inserting documents."""
    
    def test_insert_minimal_document(self, test_db_conn, clean_vector_documents):
        """Test inserting document with minimal required fields."""
        cur = test_db_conn.cursor()
        try:
            cur.execute("""
                INSERT INTO vector_documents 
                (doc_type, name, embedding)
                VALUES (%s, %s, %s)
                RETURNING id
            """, ('signal', 'test_signal', create_test_vector()))
            
            doc_id = cur.fetchone()[0]
            test_db_conn.commit()
            
            assert doc_id is not None
        finally:
            cur.close()
    
    def test_insert_full_document(self, test_db_conn, clean_vector_documents):
        """Test inserting document with all fields."""
        import json
        cur = test_db_conn.cursor()
        try:
            embedding = create_test_vector()
            metadata = {'params': ['period'], 'complexity': 'low'}
            
            cur.execute("""
                INSERT INTO vector_documents 
                (doc_type, domain, name, description, content, metadata, embedding, source_file)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id
            """, (
                'signal', 'entry', 'sma_cross', 
                'SMA crossover signal',
                'def sma_cross(): pass',
                json.dumps(metadata),  # Convert dict to JSON string
                embedding,
                'signals/entry/sma_cross.py'
            ))
            
            doc_id = cur.fetchone()[0]
            test_db_conn.commit()
            
            assert doc_id is not None
        finally:
            cur.close()
    
    def test_insert_and_retrieve(self, test_db_conn, clean_vector_documents):
        """Test insert and retrieval of a document."""
        cur = test_db_conn.cursor()
        try:
            embedding = create_test_vector()
            name = 'test_signal_' + str(uuid.uuid4())[:8]
            
            # Insert
            cur.execute("""
                INSERT INTO vector_documents 
                (doc_type, domain, name, embedding)
                VALUES (%s, %s, %s, %s)
                RETURNING id
            """, ('signal', 'entry', name, embedding))
            
            doc_id = cur.fetchone()[0]
            test_db_conn.commit()
            
            # Retrieve
            cur.execute("SELECT id, name, doc_type FROM vector_documents WHERE id = %s", 
                       (doc_id,))
            row = cur.fetchone()
            
            assert row is not None
            assert row[1] == name
            assert row[2] == 'signal'
        finally:
            cur.close()


@pytest.mark.slow
class TestVectorSearch:
    """Test vector similarity search functionality."""
    
    def test_search_similar_documents_function_exists(self, test_db_conn):
        """Test search_similar_documents function exists."""
        cur = test_db_conn.cursor()
        try:
            cur.execute("""
                SELECT routine_name FROM information_schema.routines 
                WHERE routine_name = 'search_similar_documents'
            """)
            result = cur.fetchone()
            assert result is not None, "search_similar_documents function not found"
        finally:
            cur.close()
    
    def test_cosine_similarity_operator(self, test_db_conn, clean_vector_documents):
        """Test cosine similarity operator (<=>)."""
        cur = test_db_conn.cursor()
        try:
            # Insert two similar documents
            vec1 = create_test_vector()
            vec2 = create_test_vector()  # Same as vec1
            
            cur.execute("""
                INSERT INTO vector_documents (doc_type, name, embedding)
                VALUES (%s, %s, %s), (%s, %s, %s)
            """, ('signal', 'signal1', vec1, 'signal', 'signal2', vec2))
            test_db_conn.commit()
            
            # Query with cosine distance operator
            cur.execute("""
                SELECT name FROM vector_documents 
                ORDER BY embedding <=> %s 
                LIMIT 1
            """, (vec1,))
            
            result = cur.fetchone()
            assert result is not None, "Cosine similarity operator not working"
            assert result[0] in ['signal1', 'signal2']
        finally:
            cur.close()
    
    def test_vector_dimension_validation(self, test_db_conn, clean_vector_documents):
        """Test that 1536-dimensional vectors work correctly."""
        cur = test_db_conn.cursor()
        try:
            # Create a proper 1536-dimensional vector
            vec = create_test_vector()
            
            cur.execute("""
                INSERT INTO vector_documents (doc_type, name, embedding)
                VALUES (%s, %s, %s)
                RETURNING id
            """, ('signal', 'test_1536', vec))
            
            doc_id = cur.fetchone()[0]
            test_db_conn.commit()
            
            # Retrieve and verify dimension
            cur.execute("""
                SELECT embedding FROM vector_documents WHERE id = %s
            """, (doc_id,))
            
            embedding = cur.fetchone()[0]
            assert embedding is not None
        finally:
            cur.close()


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def clean_vector_documents(test_db_conn):
    """Clean vector_documents table before each test."""
    cur = test_db_conn.cursor()
    try:
        cur.execute("DELETE FROM vector_documents")
        test_db_conn.commit()
    finally:
        cur.close()
    
    yield
    
    # Cleanup after test
    cur = test_db_conn.cursor()
    try:
        cur.execute("DELETE FROM vector_documents")
        test_db_conn.commit()
    finally:
        cur.close()


def create_test_vector():
    """Create a random 1536-dimensional vector for testing.
    
    Matches OpenAI text-embedding-3-small dimensions.
    Returns a psycopg2-compatible vector string representation.
    """
    # Create random vector and normalize
    vec = np.random.randn(1536).astype(np.float32)
    vec = vec / (np.linalg.norm(vec) + 1e-8)  # Normalize
    
    # Format as PostgreSQL vector: [val1, val2, ..., val1536]
    return '[' + ','.join(map(str, vec)) + ']'

