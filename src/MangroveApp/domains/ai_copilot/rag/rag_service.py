"""
RAG retrieval service for context-aware generation.

Orchestrates semantic search and context retrieval from the vector database.
Integrates query embedding with document search to provide relevant context
for LLM-based state machine execution.
"""

import logging
import os
from typing import List, Dict, Any, Optional

from .query_embedding import QueryEmbedder
from .vector_db import VectorDocumentRepository

logger = logging.getLogger(__name__)


class RAGRetrievalService:
    """
    Orchestrates semantic search and context retrieval.
    
    Coordinates query embedding and vector database search to retrieve
    relevant documents as context for RAG. Supports filtering by document
    type and configurable similarity thresholds.
    """
    
    def __init__(
        self,
        query_embedder: Optional[QueryEmbedder] = None,
        similarity_threshold: Optional[float] = None,
        max_results: Optional[int] = None
    ):
        """
        Initialize RAG retrieval service.
        
        Args:
            query_embedder: Optional QueryEmbedder instance
            similarity_threshold: Minimum cosine similarity (0.0-1.0), from env or 0.5
            max_results: Maximum documents to retrieve, from env or 10
        """
        self.query_embedder = query_embedder or QueryEmbedder()
        self.repo = VectorDocumentRepository()
        
        # Get from environment or use defaults
        self.similarity_threshold = float(
            similarity_threshold or os.getenv("RAG_SIMILARITY_THRESHOLD", "0.5")
        )
        self.max_results = int(
            max_results or os.getenv("RAG_MAX_RESULTS", "10")
        )
        self.result_length_limit = int(
            os.getenv("RAG_RESULT_LENGTH_LIMIT", "1000")
        )
        
        logger.info(
            f"RAGRetrievalService initialized: threshold={self.similarity_threshold}, "
            f"max_results={self.max_results}, length_limit={self.result_length_limit}"
        )
    
    def retrieve_context(
        self,
        query: str,
        doc_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant context for a query.
        
        Embeds the query and searches the vector database for semantically
        similar documents. Optionally filters by document type.
        
        Args:
            query: Search query string
            doc_type: Optional document type filter (e.g., 'signal', 'state', 'tool_spec')
            
        Returns:
            List of dictionaries with keys:
            - id: Document ID
            - doc_type: Type of document
            - name: Document name
            - description: Brief description
            - content: Full document content (truncated if needed)
            - metadata: Structured metadata
            - source_file: Original file path
            - similarity: Similarity score (0.0-1.0)
        """
        try:
            # Generate query embedding
            logger.debug(f"Retrieving context for query: {query[:50]}...")
            query_embedding = self.query_embedder.embed_query(query)
            
            # Search vector database
            results = self.repo.search_similar(
                query_embedding=query_embedding,
                limit=self.max_results,
                similarity_threshold=self.similarity_threshold,
                doc_type=doc_type
            )
            
            # Truncate content if needed
            for result in results:
                if len(result.get("content", "")) > self.result_length_limit:
                    result["content"] = (
                        result["content"][:self.result_length_limit] + "..."
                    )
            
            logger.info(
                f"Retrieved {len(results)} documents for query "
                f"(threshold={self.similarity_threshold}, doc_type={doc_type})"
            )
            
            return results
        
        except Exception as e:
            logger.error(f"Failed to retrieve context: {e}")
            return []
    
    def retrieve_for_state(
        self,
        state_name: str,
        query: str
    ) -> List[Dict[str, Any]]:
        """
        Retrieve context relevant to a specific state.
        
        Searches for documents that would be useful for the given state's
        execution. Prioritizes state definitions and related specs.
        
        Args:
            state_name: Name of the state (e.g., 'collect_user_input', 'plan_signals')
            query: Search query for the state's current task
            
        Returns:
            List of relevant documents (see retrieve_context for structure)
        """
        try:
            logger.debug(f"Retrieving context for state: {state_name}, query: {query[:50]}...")
            
            # First get documents related to this specific state
            query_embedding = self.query_embedder.embed_query(query)
            
            # Search with state filter first
            state_results = self.repo.search_similar(
                query_embedding=query_embedding,
                limit=self.max_results // 2,
                similarity_threshold=self.similarity_threshold,
                doc_type="state"
            )
            
            # Then get general specs (tool_spec, signal_spec, etc)
            spec_results = self.repo.search_similar(
                query_embedding=query_embedding,
                limit=self.max_results // 2,
                similarity_threshold=self.similarity_threshold
            )
            
            # Combine and deduplicate
            seen_ids = set()
            combined = []
            
            for result in state_results + spec_results:
                if result["id"] not in seen_ids:
                    seen_ids.add(result["id"])
                    # Truncate content
                    if len(result.get("content", "")) > self.result_length_limit:
                        result["content"] = (
                            result["content"][:self.result_length_limit] + "..."
                        )
                    combined.append(result)
            
            logger.info(
                f"Retrieved {len(combined)} documents for state '{state_name}'"
            )
            
            return combined[:self.max_results]
        
        except Exception as e:
            logger.error(f"Failed to retrieve context for state: {e}")
            return []
    
    def retrieve_signals_context(self, query: str) -> List[Dict[str, Any]]:
        """
        Retrieve signal-related context.
        
        Specialized retrieval for signal generation tasks. Searches for
        signal definitions and signal_spec documents.
        
        Args:
            query: Query related to signal generation
            
        Returns:
            List of signal-related documents
        """
        try:
            query_embedding = self.query_embedder.embed_query(query)
            
            # Search across signal and signal_spec types
            results = []
            for doc_type in ["signal", "signal_spec"]:
                docs = self.repo.search_similar(
                    query_embedding=query_embedding,
                    limit=self.max_results // 2,
                    similarity_threshold=self.similarity_threshold,
                    doc_type=doc_type
                )
                results.extend(docs)
            
            # Deduplicate and truncate
            seen_ids = set()
            unique_results = []
            for result in results:
                if result["id"] not in seen_ids:
                    seen_ids.add(result["id"])
                    if len(result.get("content", "")) > self.result_length_limit:
                        result["content"] = (
                            result["content"][:self.result_length_limit] + "..."
                        )
                    unique_results.append(result)
            
            logger.info(f"Retrieved {len(unique_results)} signal-related documents")
            return unique_results[:self.max_results]
        
        except Exception as e:
            logger.error(f"Failed to retrieve signal context: {e}")
            return []

