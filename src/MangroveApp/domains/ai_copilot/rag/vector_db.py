"""
Vector database operations and initialization.

Handles storage and retrieval of vectorized documents from PostgreSQL.
"""

import logging
import json
import os
from typing import List, Optional, Dict, Any
from pathlib import Path

import psycopg2
from psycopg2.extras import Json
from pgvector.psycopg2 import register_vector

from MangroveApp.utils.db_transaction import DatabaseTransaction
from .document_ingestion import DocumentIngestionService, Document, DocumentType, MetadataExtractor
from .vectorization import VectorizerService, VectorDocument

logger = logging.getLogger(__name__)


class VectorDocumentRepository:
    """
    Repository for vector document database operations.
    
    Handles insertion, retrieval, and searching of VectorDocument objects
    in the PostgreSQL vector database. Uses DatabaseTransaction for atomic
    operations and proper connection management.
    """
    
    @staticmethod
    def insert_document(doc: VectorDocument) -> int:
        """
        Insert a vectorized document into vector_documents table.
        
        Stores a single VectorDocument in the database for semantic search.
        The document's embedding is stored as a pgvector type for efficient
        similarity queries.
        
        Args:
            doc: VectorDocument object containing doc_type, name, description,
                content, metadata, embedding, and optional source_file
            
        Returns:
            Integer ID of the inserted document (assigned by database)
            
        Raises:
            Exception: If database insertion fails (connection error, constraint
                      violation, etc)
        """
        try:
            with DatabaseTransaction() as conn:
                register_vector(conn)
                cur = conn.cursor()
                
                cur.execute("""
                    INSERT INTO vector_documents 
                    (doc_type, name, description, content, metadata, embedding, semantic_content_length, source_file)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id
                """, (
                    doc.doc_type,
                    doc.name,
                    doc.description,
                    doc.content,
                    Json(doc.metadata),
                    doc.embedding,
                    doc.semantic_content_length,
                    doc.source_file
                ))
                
                doc_id = cur.fetchone()[0]
                cur.close()
            
            logger.info(f"Inserted vector document: {doc.name} (id={doc_id})")
            return doc_id
        
        except Exception as e:
            logger.error(f"Failed to insert vector document: {e}")
            raise
    
    @staticmethod
    def insert_batch(documents: List[VectorDocument]) -> List[int]:
        """
        Insert multiple vectorized documents efficiently.
        
        Inserts multiple VectorDocument objects in a single transaction
        for atomicity and better performance. All documents are inserted
        or none are if an error occurs.
        
        Args:
            documents: List of VectorDocument objects to insert
            
        Returns:
            List of integer IDs for inserted documents (assigned by database)
            
        Raises:
            Exception: If any insertion fails (connection error, constraint
                      violation, etc)
        """
        if not documents:
            logger.debug("No documents to batch insert")
            return []
        
        try:
            with DatabaseTransaction() as conn:
                register_vector(conn)
                cur = conn.cursor()
                
                ids = []
                for doc in documents:
                    cur.execute("""
                        INSERT INTO vector_documents 
                        (doc_type, name, description, content, metadata, embedding, semantic_content_length, source_file)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                        RETURNING id
                    """, (
                        doc.doc_type,
                        doc.name,
                        doc.description,
                        doc.content,
                        Json(doc.metadata),
                        doc.embedding,
                        doc.semantic_content_length,
                        doc.source_file
                    ))
                    doc_id = cur.fetchone()[0]
                    ids.append(doc_id)
                
                cur.close()
            
            logger.info(f"Batch inserted {len(ids)} vector documents")
            return ids
        
        except Exception as e:
            logger.error(f"Failed to insert batch: {e}")
            raise
    
    @staticmethod
    def count() -> int:
        """
        Get total count of documents in vector_documents table.
        
        Returns a count of all documents currently stored in the vector
        database. Useful for monitoring or checking if seeding is needed.
        
        Returns:
            Integer count of documents in the table
        """
        try:
            with DatabaseTransaction() as conn:
                cur = conn.cursor()
                cur.execute("SELECT COUNT(*) FROM vector_documents")
                count = cur.fetchone()[0]
                cur.close()
            return count
        except Exception as e:
            logger.error(f"Failed to count documents: {e}")
            return 0
    
    @staticmethod
    def search_similar(
        query_embedding: List[float],
        limit: int = 10,
        similarity_threshold: float = 0.5,
        doc_type: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Search for semantically similar documents using pgvector cosine similarity.

        Args:
            query_embedding: 1536-dim list from text-embedding-3-small
            limit: Max results to return
            similarity_threshold: Minimum cosine similarity to include (0-1)
            doc_type: Optional document type filter

        Returns:
            List of dictionaries with document fields and similarity score
        """
        from MangroveApp.utils.utils import Utils

        conn = None
        cur = None
        try:
            conn = Utils.db_connect()
            register_vector(conn)
            cur = conn.cursor()

            # pgvector requires text literal "[0.12,0.34,...]"
            vector_str = "[" + ",".join(f"{x:.6f}" for x in query_embedding) + "]"

            # WHERE clause and parameter list
            where_sql = "1=1"
            params = [vector_str, vector_str, similarity_threshold]
            
            if doc_type:
                where_sql += " AND doc_type = %s"
                params.append(doc_type)
            
            params.append(limit)

            sql = f"""
                SELECT
                    id,
                    doc_type,
                    name,
                    description,
                    content,
                    metadata,
                    source_file,
                    1 - (embedding <=> %s) AS similarity
                FROM vector_documents
                WHERE (1 - (embedding <=> %s)) >= %s
                  AND {where_sql}
                ORDER BY similarity DESC
                LIMIT %s;
            """

            cur.execute(sql, params)
            rows = cur.fetchall()
            logger.info(f"Query returned {len(rows)} rows")

            documents = [
                {
                    "id": r[0],
                    "doc_type": r[1],
                    "name": r[2],
                    "description": r[3],
                    "content": r[4],
                    "metadata": r[5],
                    "source_file": r[6],
                    "similarity": float(r[7]),
                }
                for r in rows
            ]

            logger.debug(
                f"Found {len(documents)} similar documents "
                f"(threshold={similarity_threshold}, limit={limit})"
            )
            return documents

        except Exception as e:
            logger.error(f"Failed to search similar documents: {e}", exc_info=True)
            return []

        finally:
            # Always close resources safely
            try:
                if cur:
                    cur.close()
                if conn:
                    conn.close()
            except Exception:
                pass


def _create_corpus_documents(documents: List[Document]) -> List[Document]:
    """
    Create state machine corpus document for improved semantic search.
    
    Only creates state_machine_corpus combining all state machine context
    and workflow information into one unified reference document.
    
    Args:
        documents: Original list of parsed documents
        
    Returns:
        List of newly created corpus documents (0 or 1)
    """
    corpus_docs = []
    
    # Only create state_machine_corpus
    # Find the state machine definition document
    state_machine_doc = None
    for d in documents:
        if d.doc_type == DocumentType.STATE_MACHINE and d.name == "state_machine_definition":
            state_machine_doc = d
            break
    
    # If found, it's already comprehensive so no need to create a corpus version
    # The individual documents (enriched from mirror file) are sufficient
    logger.debug("Skipping corpus document creation (using enriched individual documents instead)")
    
    return corpus_docs


def init_vector_db() -> int:
    """
    Initialize vector database on application startup.
    
    One-time seeding operation that:
    1. Parses all configuration and specification documents
    2. Enriches documents with semantic context (name, type, description, metadata)
    3. Creates corpus documents combining related documents by type
    4. Generates embeddings from semantically enriched content
    5. Stores all documents in PostgreSQL vector database
    
    This function is idempotent - if documents are already present in the database,
    it skips the seeding process to avoid duplication.
    
    Semantic Enrichment Strategy:
    - Individual embeddings generated from: name + type + description + metadata + content
    - This turns short documents (100-600 chars) into semantic-rich content (700-1000+ chars)
    - Improves cosine similarity matching for retrieval queries
    
    Corpus Documents:
    - signals_corpus: Combined all signal definitions for cross-signal queries
    - states_corpus: Combined all state instructions for workflow queries
    - specs_corpus: Combined all specifications for cross-spec discovery
    
    Document types included:
    - State machine definition (state_machine.json)
    - Per-state prompts and instructions (state_prompts.json)
    - Signal metadata and behaviors (signals_metadata.json)
    - Tool specifications for MCP (tool_spec.json)
    - Signal generation requirements (signal_spec.json)
    - Strategy validation specifications (strategy_validation_spec.json)
    - Backtest performance thresholds (threshold_spec.json)
    
    Returns:
        Integer count of documents inserted (0 if database already seeded)
        
    Raises:
        Exception: If document parsing, embedding generation, or database
                  insertion fails
    """
    try:
        # Check if already seeded
        existing_count = VectorDocumentRepository.count()
        if existing_count > 0:
            logger.info(f"Vector database already seeded with {existing_count} documents")
            return 0
        
        logger.info("Initializing vector database...")
        
        # Get file paths from environment configuration
        context_dir = os.getenv("CONTEXT_DIR_PATH", "src/MangroveApp/domains/ai_copilot/context")
        prompts_dir = os.getenv("PROMPTS_DIR_PATH", "src/MangroveApp/domains/ai_copilot/prompts")
        agentic_dir = os.getenv("AGENTIC_DIR_PATH", "src/MangroveApp/domains/ai_copilot/agentic")
        indicators_dir = os.getenv("INDICATORS_DIR_PATH", "src/MangroveApp/domains/indicators")
        
        signals_file = Path(indicators_dir) / "signals_metadata.json"
        tool_spec_file = Path(agentic_dir) / "tool_spec.json"
        signal_spec_file = Path(agentic_dir) / "signal_spec.json"
        validation_spec_file = Path(agentic_dir) / "strategy_validation_spec.json"
        threshold_file = Path(agentic_dir) / "threshold_spec.json"
        state_machine_file = Path(context_dir) / "state_machine.json"
        state_prompts_file = Path(prompts_dir) / "state_prompts.json"
        
        # Parse all documents
        logger.info("Parsing documents...")
        service = DocumentIngestionService()
        documents = list(service.ingest_all(
            state_machine_file=str(state_machine_file),
            state_prompts_file=str(state_prompts_file),
            signals_metadata_file=str(signals_file),
            tool_spec_file=str(tool_spec_file),
            signal_spec_file=str(signal_spec_file),
            strategy_validation_spec_file=str(validation_spec_file),
            threshold_spec_file=str(threshold_file)
        ))
        
        logger.info(f"Parsed {len(documents)} documents")
        
        # Enrich document metadata with searchable tags
        # Adds domain-specific tags for better filtering and discovery
        logger.info("Enriching document metadata with searchable tags...")
        documents_with_enriched_metadata = []
        for doc in documents:
            enriched_metadata = MetadataExtractor.extract_metadata(doc)
            doc.metadata = enriched_metadata
            documents_with_enriched_metadata.append(doc)
        logger.info(f"Enriched {len(documents_with_enriched_metadata)} documents with metadata")
        documents = documents_with_enriched_metadata
        
        # Create corpus documents for hybrid semantic search
        # These combined documents give queries "big, semantically rich targets"
        # to match against, improving retrieval quality for cross-document queries
        logger.info("Creating corpus documents for improved semantic search...")
        corpus_documents = _create_corpus_documents(documents)
        if corpus_documents:
            documents.extend(corpus_documents)
            logger.info(f"Added {len(corpus_documents)} corpus documents")
        
        # Vectorize all documents (both individual and corpus)
        # Each embedding is generated from semantically enriched content:
        # name, type, description, metadata, and content combined
        logger.info(f"Vectorizing {len(documents)} documents (enriched semantic content)...")
        vectorizer = VectorizerService()
        vector_docs = vectorizer.vectorize_documents(documents)
        
        # Store in database
        logger.info("Storing vectorized documents...")
        VectorDocumentRepository.insert_batch(vector_docs)
        
        logger.info(f"Vector database initialization complete. Stored {len(vector_docs)} documents.")
        return len(vector_docs)
    
    except Exception as e:
        logger.error(f"Failed to initialize vector database: {e}")
        raise

