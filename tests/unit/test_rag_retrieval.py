"""
Unit tests for RAG retrieval service.

Tests query embedding, vector search, and context retrieval without making
real API calls or database queries (mocked).
"""

import pytest
from unittest.mock import Mock, patch, MagicMock

from MangroveApp.domains.ai_copilot.rag.query_embedding import QueryEmbedder
from MangroveApp.domains.ai_copilot.rag.rag_service import RAGRetrievalService


class TestQueryEmbedder:
    """Test query embedding functionality"""
    
    def test_query_embedder_initialization(self):
        """Verify QueryEmbedder initializes with embedder"""
        mock_embedder = Mock()
        embedder = QueryEmbedder(embedder=mock_embedder)
        
        assert embedder.embedder == mock_embedder
    
    def test_embed_query_basic(self):
        """Verify embed_query generates embedding for query"""
        mock_embedder = Mock()
        mock_embedder.embed_text.return_value = [0.1] * 1536
        
        embedder = QueryEmbedder(embedder=mock_embedder)
        result = embedder.embed_query("what is RSI?")
        
        assert len(result) == 1536
        mock_embedder.embed_text.assert_called_once()
    
    def test_embed_query_empty_raises_error(self):
        """Verify embed_query raises error for empty query"""
        mock_embedder = Mock()
        embedder = QueryEmbedder(embedder=mock_embedder)
        
        with pytest.raises(ValueError, match="empty"):
            embedder.embed_query("")
    
    def test_embed_query_whitespace_raises_error(self):
        """Verify embed_query raises error for whitespace-only query"""
        mock_embedder = Mock()
        embedder = QueryEmbedder(embedder=mock_embedder)
        
        with pytest.raises(ValueError, match="empty"):
            embedder.embed_query("   ")
    
    def test_embed_query_strips_whitespace(self):
        """Verify embed_query strips whitespace from query"""
        mock_embedder = Mock()
        mock_embedder.embed_text.return_value = [0.1] * 1536
        
        embedder = QueryEmbedder(embedder=mock_embedder)
        embedder.embed_query("  test query  ")
        
        # Check that stripped query was passed
        call_args = mock_embedder.embed_text.call_args
        assert call_args[0][0] == "test query"
    
    def test_embed_queries_batch(self):
        """Verify embed_queries uses batch API"""
        mock_embedder = Mock()
        mock_embedder.embed_batch.return_value = [
            [0.1] * 1536,
            [0.2] * 1536,
        ]
        
        embedder = QueryEmbedder(embedder=mock_embedder)
        results = embedder.embed_queries(["query1", "query2"])
        
        assert len(results) == 2
        mock_embedder.embed_batch.assert_called_once()
    
    def test_embed_queries_filters_empty(self):
        """Verify embed_queries filters empty queries"""
        mock_embedder = Mock()
        mock_embedder.embed_batch.return_value = [[0.1] * 1536]
        
        embedder = QueryEmbedder(embedder=mock_embedder)
        results = embedder.embed_queries(["", "valid query", "  "])
        
        # Only valid query should be passed
        call_args = mock_embedder.embed_batch.call_args
        assert len(call_args[0][0]) == 1
        assert call_args[0][0][0] == "valid query"
    
    def test_embed_queries_raises_if_all_empty(self):
        """Verify embed_queries raises if all queries are empty"""
        mock_embedder = Mock()
        embedder = QueryEmbedder(embedder=mock_embedder)
        
        with pytest.raises(ValueError, match="No valid"):
            embedder.embed_queries(["", "  ", ""])


class TestRAGRetrievalService:
    """Test RAG retrieval service"""
    
    def test_service_initialization(self):
        """Verify RAGRetrievalService initializes correctly"""
        mock_embedder = Mock()
        service = RAGRetrievalService(
            query_embedder=mock_embedder,
            similarity_threshold=0.6,
            max_results=5
        )
        
        assert service.query_embedder == mock_embedder
        assert service.similarity_threshold == 0.6
        assert service.max_results == 5
    
    def test_retrieve_context_success(self):
        """Verify retrieve_context retrieves documents"""
        mock_embedder = Mock()
        mock_embedder.embed_query.return_value = [0.1] * 1536
        
        mock_repo = Mock()
        mock_repo.search_similar.return_value = [
            {
                "id": 1,
                "doc_type": "signal",
                "name": "SMA",
                "description": "Simple Moving Average",
                "content": "Short content",
                "metadata": {},
                "source_file": "signals.json",
                "similarity": 0.8
            }
        ]
        
        service = RAGRetrievalService(query_embedder=mock_embedder)
        service.repo = mock_repo
        
        results = service.retrieve_context("What is SMA?")
        
        assert len(results) == 1
        assert results[0]["name"] == "SMA"
        mock_repo.search_similar.assert_called_once()
    
    def test_retrieve_context_with_doc_type_filter(self):
        """Verify retrieve_context filters by doc_type"""
        mock_embedder = Mock()
        mock_embedder.embed_query.return_value = [0.1] * 1536
        
        mock_repo = Mock()
        mock_repo.search_similar.return_value = []
        
        service = RAGRetrievalService(query_embedder=mock_embedder)
        service.repo = mock_repo
        
        service.retrieve_context("query", doc_type="signal")
        
        # Verify doc_type was passed
        call_kwargs = mock_repo.search_similar.call_args.kwargs
        assert call_kwargs["doc_type"] == "signal"
    
    def test_retrieve_context_handles_error(self):
        """Verify retrieve_context returns empty list on error"""
        mock_embedder = Mock()
        mock_embedder.embed_query.side_effect = Exception("API error")
        
        service = RAGRetrievalService(query_embedder=mock_embedder)
        results = service.retrieve_context("query")
        
        assert results == []
    
    def test_retrieve_for_state(self):
        """Verify retrieve_for_state retrieves state-specific context"""
        mock_embedder = Mock()
        mock_embedder.embed_query.return_value = [0.1] * 1536
        
        mock_repo = Mock()
        mock_repo.search_similar.side_effect = [
            [{"id": 1, "doc_type": "state", "content": "short"}],
            [{"id": 2, "doc_type": "tool_spec", "content": "short"}]
        ]
        
        service = RAGRetrievalService(query_embedder=mock_embedder)
        service.repo = mock_repo
        
        results = service.retrieve_for_state("collect_user_input", "get user input")
        
        # Should have combined results
        assert len(results) >= 1
        # search_similar should be called twice (state + general)
        assert mock_repo.search_similar.call_count == 2
    
    def test_retrieve_for_state_deduplicates(self):
        """Verify retrieve_for_state deduplicates results"""
        mock_embedder = Mock()
        mock_embedder.embed_query.return_value = [0.1] * 1536
        
        mock_repo = Mock()
        same_doc = {"id": 1, "doc_type": "state", "content": "short"}
        mock_repo.search_similar.side_effect = [
            [same_doc],
            [same_doc]  # Duplicate
        ]
        
        service = RAGRetrievalService(query_embedder=mock_embedder)
        service.repo = mock_repo
        
        results = service.retrieve_for_state("state", "query")
        
        # Should only have 1 result despite being in both calls
        assert len(results) == 1
    
    def test_retrieve_signals_context(self):
        """Verify retrieve_signals_context retrieves signal docs"""
        mock_embedder = Mock()
        mock_embedder.embed_query.return_value = [0.1] * 1536
        
        mock_repo = Mock()
        mock_repo.search_similar.side_effect = [
            [{"id": 1, "doc_type": "signal", "content": "short"}],
            [{"id": 2, "doc_type": "signal_spec", "content": "short"}]
        ]
        
        service = RAGRetrievalService(query_embedder=mock_embedder)
        service.repo = mock_repo
        
        results = service.retrieve_signals_context("RSI signal")
        
        assert len(results) >= 1
        # Should search both signal and signal_spec
        assert mock_repo.search_similar.call_count == 2
    
    def test_similarity_threshold_config(self):
        """Verify similarity threshold is used in search"""
        mock_embedder = Mock()
        mock_embedder.embed_query.return_value = [0.1] * 1536
        
        mock_repo = Mock()
        mock_repo.search_similar.return_value = []
        
        service = RAGRetrievalService(
            query_embedder=mock_embedder,
            similarity_threshold=0.7
        )
        service.repo = mock_repo
        
        service.retrieve_context("query")
        
        # Verify threshold was used
        call_kwargs = mock_repo.search_similar.call_args.kwargs
        assert call_kwargs["similarity_threshold"] == 0.7
    
    def test_max_results_config(self):
        """Verify max_results limit is applied"""
        mock_embedder = Mock()
        mock_embedder.embed_query.return_value = [0.1] * 1536
        
        mock_repo = Mock()
        mock_repo.search_similar.return_value = []
        
        service = RAGRetrievalService(
            query_embedder=mock_embedder,
            max_results=20
        )
        service.repo = mock_repo
        
        service.retrieve_context("query")
        
        # Verify limit was used
        call_kwargs = mock_repo.search_similar.call_args.kwargs
        assert call_kwargs["limit"] == 20

