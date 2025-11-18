"""
Unit tests for RAG vectorization pipeline.

Tests embedding generation, vector normalization, text truncation, and
VectorDocument creation without making real API calls.
"""

import pytest
import numpy as np
from unittest.mock import Mock, patch, MagicMock
from typing import List

from MangroveApp.domains.ai_copilot.rag.vectorization import (
    VectorDocument,
    OpenAIEmbedder,
    VectorizerService,
)
from MangroveApp.domains.ai_copilot.rag.document_ingestion import (
    DocumentType,
    Document,
)


class TestVectorDocument:
    """Test VectorDocument dataclass"""
    
    def test_vector_document_creation(self):
        """Verify VectorDocument can be created with required fields"""
        embedding = [0.1] * 1536
        doc = VectorDocument(
            doc_type="SIGNAL",
            name="test_signal",
            description="Test description",
            content="Test content",
            metadata={"key": "value"},
            embedding=embedding,
            source_file="test.json"
        )
        
        assert doc.doc_type == "SIGNAL"
        assert doc.name == "test_signal"
        assert doc.description == "Test description"
        assert doc.content == "Test content"
        assert doc.metadata == {"key": "value"}
        assert len(doc.embedding) == 1536
        assert doc.source_file == "test.json"
    
    def test_vector_document_without_source_file(self):
        """Verify VectorDocument works without optional source_file"""
        embedding = [0.1] * 1536
        doc = VectorDocument(
            doc_type="STATE_MACHINE",
            name="workflow",
            description="State machine",
            content="content",
            metadata={},
            embedding=embedding
        )
        
        assert doc.source_file is None
    
    def test_vector_document_no_domain_field(self):
        """Verify VectorDocument does not have domain field"""
        embedding = [0.1] * 1536
        doc = VectorDocument(
            doc_type="SIGNAL",
            name="signal",
            description="desc",
            content="content",
            metadata={},
            embedding=embedding
        )
        
        # Should not have domain attribute
        assert not hasattr(doc, 'domain')


class TestOpenAIEmbedder:
    """Test OpenAI embedding generation"""
    
    @patch('MangroveApp.domains.ai_copilot.rag.vectorization.openai.OpenAI')
    def test_embedder_initialization(self, mock_openai_class):
        """Verify OpenAIEmbedder initializes with API key"""
        mock_client = Mock()
        mock_openai_class.return_value = mock_client
        
        embedder = OpenAIEmbedder(api_key="test_key")
        
        assert embedder.client == mock_client
        assert embedder.MODEL == "text-embedding-3-small"
        assert embedder.MAX_CHARS == 8191
    
    @patch('MangroveApp.domains.ai_copilot.rag.vectorization.openai.OpenAI')
    def test_embedder_initialization_without_key(self, mock_openai_class):
        """Verify OpenAIEmbedder initializes without explicit API key"""
        mock_client = Mock()
        mock_openai_class.return_value = mock_client
        
        embedder = OpenAIEmbedder()
        
        assert embedder.client == mock_client
    
    @patch('MangroveApp.domains.ai_copilot.rag.vectorization.openai.OpenAI')
    def test_embed_text_basic(self, mock_openai_class):
        """Verify embed_text generates and normalizes embedding"""
        mock_client = Mock()
        mock_openai_class.return_value = mock_client
        
        # Create mock embedding (unnormalized)
        raw_embedding = np.array([1.0] * 1536, dtype=np.float32)
        mock_response = Mock()
        mock_response.data = [Mock(embedding=raw_embedding.tolist())]
        mock_client.embeddings.create.return_value = mock_response
        
        embedder = OpenAIEmbedder()
        embedding = embedder.embed_text("test text")
        
        # Verify it's normalized (L2 norm should be ~1.0)
        norm = np.linalg.norm(embedding)
        assert abs(norm - 1.0) < 0.001, f"Expected norm ~1.0, got {norm}"
        
        # Verify API was called
        mock_client.embeddings.create.assert_called_once()
        call_args = mock_client.embeddings.create.call_args
        assert call_args.kwargs['model'] == "text-embedding-3-small"
        assert call_args.kwargs['input'] == "test text"
    
    @patch('MangroveApp.domains.ai_copilot.rag.vectorization.openai.OpenAI')
    def test_embed_text_truncation(self, mock_openai_class):
        """Verify embed_text truncates text exceeding MAX_CHARS"""
        mock_client = Mock()
        mock_openai_class.return_value = mock_client
        
        raw_embedding = np.array([0.5] * 1536, dtype=np.float32)
        mock_response = Mock()
        mock_response.data = [Mock(embedding=raw_embedding.tolist())]
        mock_client.embeddings.create.return_value = mock_response
        
        embedder = OpenAIEmbedder()
        long_text = "x" * (embedder.MAX_CHARS + 100)
        
        with patch('MangroveApp.domains.ai_copilot.rag.vectorization.logger') as mock_logger:
            embedding = embedder.embed_text(long_text)
            
            # Verify warning was logged
            mock_logger.warning.assert_called_once()
            assert "truncating" in mock_logger.warning.call_args[0][0].lower()
        
        # Verify text was truncated
        call_args = mock_client.embeddings.create.call_args
        sent_text = call_args.kwargs['input']
        assert len(sent_text) == embedder.MAX_CHARS
    
    @patch('MangroveApp.domains.ai_copilot.rag.vectorization.openai.OpenAI')
    def test_embed_text_no_dimensions_parameter(self, mock_openai_class):
        """Verify embed_text does not pass dimensions parameter"""
        mock_client = Mock()
        mock_openai_class.return_value = mock_client
        
        raw_embedding = np.array([0.1] * 1536, dtype=np.float32)
        mock_response = Mock()
        mock_response.data = [Mock(embedding=raw_embedding.tolist())]
        mock_client.embeddings.create.return_value = mock_response
        
        embedder = OpenAIEmbedder()
        embedder.embed_text("test")
        
        # Verify dimensions was NOT passed
        call_args = mock_client.embeddings.create.call_args
        assert 'dimensions' not in call_args.kwargs
    
    @patch('MangroveApp.domains.ai_copilot.rag.vectorization.openai.OpenAI')
    def test_embed_batch(self, mock_openai_class):
        """Verify embed_batch generates normalized embeddings for multiple texts"""
        mock_client = Mock()
        mock_openai_class.return_value = mock_client
        
        # Create mock embeddings
        raw_embeddings = [
            np.array([1.0] * 1536, dtype=np.float32).tolist(),
            np.array([2.0] * 1536, dtype=np.float32).tolist(),
        ]
        mock_response = Mock()
        mock_response.data = [
            Mock(index=0, embedding=raw_embeddings[0]),
            Mock(index=1, embedding=raw_embeddings[1]),
        ]
        mock_client.embeddings.create.return_value = mock_response
        
        embedder = OpenAIEmbedder()
        texts = ["text1", "text2"]
        embeddings = embedder.embed_batch(texts)
        
        assert len(embeddings) == 2
        # Verify each is normalized
        for embedding in embeddings:
            norm = np.linalg.norm(embedding)
            assert abs(norm - 1.0) < 0.001
    
    @patch('MangroveApp.domains.ai_copilot.rag.vectorization.openai.OpenAI')
    def test_embed_batch_ordering(self, mock_openai_class):
        """Verify embed_batch maintains correct ordering of results"""
        mock_client = Mock()
        mock_openai_class.return_value = mock_client
        
        # Create distinctly different embeddings
        raw_embedding1 = [1.0] + [0.0] * 1535  # index 0
        raw_embedding2 = [0.0] * 1535 + [1.0]  # index 1
        
        # API returns out of order (index 1 first, then index 0)
        mock_response = Mock()
        mock_response.data = [
            Mock(index=1, embedding=raw_embedding2),
            Mock(index=0, embedding=raw_embedding1),
        ]
        mock_client.embeddings.create.return_value = mock_response
        
        embedder = OpenAIEmbedder()
        embeddings = embedder.embed_batch(["first", "second"])
        
        # After sorting by index, embeddings[0] should have 1.0 at position 0
        # embeddings[1] should have 1.0 at position 1535
        assert embeddings[0][0] > embeddings[0][1535]
        assert embeddings[1][1535] > embeddings[1][0]
    
    @patch('MangroveApp.domains.ai_copilot.rag.vectorization.openai.OpenAI')
    def test_embed_batch_truncation(self, mock_openai_class):
        """Verify embed_batch truncates texts exceeding MAX_CHARS"""
        mock_client = Mock()
        mock_openai_class.return_value = mock_client
        
        raw_embedding = [0.1] * 1536
        mock_response = Mock()
        mock_response.data = [
            Mock(index=0, embedding=raw_embedding),
            Mock(index=1, embedding=raw_embedding),
        ]
        mock_client.embeddings.create.return_value = mock_response
        
        embedder = OpenAIEmbedder()
        long_text = "x" * (embedder.MAX_CHARS + 100)
        texts = [long_text, "short"]
        
        with patch('MangroveApp.domains.ai_copilot.rag.vectorization.logger') as mock_logger:
            embeddings = embedder.embed_batch(texts)
            
            # Verify warning was logged
            mock_logger.warning.assert_called_once()
        
        # Verify first text was truncated
        call_args = mock_client.embeddings.create.call_args
        sent_texts = call_args.kwargs['input']
        assert len(sent_texts[0]) == embedder.MAX_CHARS


class TestVectorizerService:
    """Test document vectorization orchestration"""
    
    def test_vectorizer_initialization(self):
        """Verify VectorizerService initializes with embedder"""
        mock_embedder = Mock(spec=OpenAIEmbedder)
        vectorizer = VectorizerService(embedder=mock_embedder)
        
        assert vectorizer.embedder == mock_embedder
    
    def test_vectorizer_initialization_creates_embedder(self):
        """Verify VectorizerService creates embedder if not provided"""
        with patch('MangroveApp.domains.ai_copilot.rag.vectorization.OpenAIEmbedder'):
            vectorizer = VectorizerService()
            
            assert vectorizer.embedder is not None
    
    def test_vectorize_document(self):
        """Verify vectorize_document creates VectorDocument"""
        mock_embedder = Mock(spec=OpenAIEmbedder)
        mock_embedder.embed_text.return_value = [0.1] * 1536
        
        vectorizer = VectorizerService(embedder=mock_embedder)
        
        doc = Document(
            doc_type=DocumentType.SIGNAL,
            name="test_signal",
            description="A test signal",
            content="Signal content",
            metadata={"key": "value"}
        )
        
        vector_doc = vectorizer.vectorize_document(doc)
        
        assert isinstance(vector_doc, VectorDocument)
        assert vector_doc.doc_type == "signal"
        assert vector_doc.name == "test_signal"
        assert vector_doc.description == "A test signal"
        assert vector_doc.content == "Signal content"
        assert vector_doc.metadata == {"key": "value"}
        assert len(vector_doc.embedding) == 1536
        assert mock_embedder.embed_text.called
    
    def test_vectorize_documents_batch(self):
        """Verify vectorize_documents uses batch API"""
        mock_embedder = Mock(spec=OpenAIEmbedder)
        mock_embedder.embed_batch.return_value = [
            [0.1] * 1536,
            [0.2] * 1536,
        ]
        
        vectorizer = VectorizerService(embedder=mock_embedder)
        
        docs = [
            Document(
                doc_type=DocumentType.SIGNAL,
                name="signal1",
                description="desc1",
                content="content1",
                metadata={}
            ),
            Document(
                doc_type=DocumentType.TOOL_SPEC,
                name="tool1",
                description="desc2",
                content="content2",
                metadata={}
            ),
        ]
        
        vector_docs = vectorizer.vectorize_documents(docs)
        
        assert len(vector_docs) == 2
        assert vector_docs[0].name == "signal1"
        assert vector_docs[1].name == "tool1"
        mock_embedder.embed_batch.assert_called_once()
    
    def test_vectorize_documents_empty_list(self):
        """Verify vectorize_documents handles empty list"""
        mock_embedder = Mock(spec=OpenAIEmbedder)
        vectorizer = VectorizerService(embedder=mock_embedder)
        
        vector_docs = vectorizer.vectorize_documents([])
        
        assert vector_docs == []
        mock_embedder.embed_batch.assert_not_called()
    
    def test_vectorize_document_preserves_source_file(self):
        """Verify vectorize_document preserves source_file field"""
        mock_embedder = Mock(spec=OpenAIEmbedder)
        mock_embedder.embed_text.return_value = [0.1] * 1536
        
        vectorizer = VectorizerService(embedder=mock_embedder)
        
        doc = Document(
            doc_type=DocumentType.STATE_MACHINE,
            name="state_machine",
            description="SM",
            content="content",
            metadata={},
            source_file="state_machine.json"
        )
        
        vector_doc = vectorizer.vectorize_document(doc)
        
        assert vector_doc.source_file == "state_machine.json"


class TestNormalization:
    """Test vector normalization correctness"""
    
    def test_vector_normalization_correctness(self):
        """Verify L2 normalization produces unit vectors"""
        # Create a test vector
        test_vec = np.array([3.0, 4.0] + [0.0] * 1534, dtype=np.float32)
        
        # Normalize it
        test_vec /= np.linalg.norm(test_vec)
        
        # Verify norm is 1
        norm = np.linalg.norm(test_vec)
        assert abs(norm - 1.0) < 0.0001
    
    def test_embedding_returns_float_list(self):
        """Verify normalized embedding returns as float list not numpy array"""
        with patch('MangroveApp.domains.ai_copilot.rag.vectorization.openai.OpenAI') as mock_openai_class:
            mock_client = Mock()
            mock_openai_class.return_value = mock_client
            
            raw_embedding = [1.0] * 1536
            mock_response = Mock()
            mock_response.data = [Mock(embedding=raw_embedding)]
            mock_client.embeddings.create.return_value = mock_response
            
            embedder = OpenAIEmbedder()
            embedding = embedder.embed_text("test")
            
            assert isinstance(embedding, list)
            assert all(isinstance(x, float) for x in embedding)

