"""
Query embedding service for RAG retrieval.

Generates vector embeddings for user queries using the same normalization
as document embeddings, enabling semantic similarity search.
"""

import logging
from typing import List, Optional

from .vectorization import OpenAIEmbedder

logger = logging.getLogger(__name__)


class QueryEmbedder:
    """
    Generates embeddings for search queries.
    
    Wraps OpenAIEmbedder to handle query-specific operations like
    preprocessing and validation. Uses same normalization as documents
    for compatible similarity comparisons.
    """
    
    def __init__(self, embedder: Optional[OpenAIEmbedder] = None):
        """
        Initialize query embedder.
        
        Args:
            embedder: Optional OpenAIEmbedder instance. Creates new if not provided.
        """
        self.embedder = embedder or OpenAIEmbedder()
        logger.info("QueryEmbedder initialized")
    
    def embed_query(self, query: str) -> List[float]:
        """
        Generate embedding for a single search query.
        
        Preprocesses the query and generates a normalized embedding vector.
        Uses same embedding model and normalization as documents.
        
        Args:
            query: Search query string
            
        Returns:
            List of 1536 floats representing the L2-normalized query embedding
            
        Raises:
            ValueError: If query is empty or too short
            Exception: If embedding generation fails
        """
        if not query or not query.strip():
            raise ValueError("Query cannot be empty")
        
        query = query.strip()
        logger.debug(f"Embedding query: {query[:50]}...")
        
        try:
            embedding = self.embedder.embed_text(query)
            logger.debug(f"Query embedding generated (length={len(embedding)})")
            return embedding
        except Exception as e:
            logger.error(f"Failed to embed query: {e}")
            raise
    
    def embed_queries(self, queries: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple search queries efficiently.
        
        Uses batch API for better performance. Skips empty queries with warning.
        
        Args:
            queries: List of query strings to embed
            
        Returns:
            List of embedding vectors, one per query
            
        Raises:
            ValueError: If queries list is empty
            Exception: If embedding generation fails
        """
        if not queries:
            raise ValueError("Queries list cannot be empty")
        
        # Filter out empty queries
        valid_queries = [q.strip() for q in queries if q and q.strip()]
        
        if not valid_queries:
            raise ValueError("No valid queries provided")
        
        if len(valid_queries) < len(queries):
            skipped = len(queries) - len(valid_queries)
            logger.warning(f"Skipped {skipped} empty queries")
        
        logger.debug(f"Embedding {len(valid_queries)} queries in batch mode")
        
        try:
            embeddings = self.embedder.embed_batch(valid_queries)
            logger.debug(f"Generated {len(embeddings)} query embeddings")
            return embeddings
        except Exception as e:
            logger.error(f"Failed to embed queries: {e}")
            raise

