"""
Vectorization module for RAG document embedding.

Handles conversion of documents to vector embeddings using OpenAI API
and storage in PostgreSQL vector database.
"""

import logging
from typing import List, Optional
from dataclasses import dataclass
import numpy as np
import openai

from .document_ingestion import Document

logger = logging.getLogger(__name__)


@dataclass
class VectorDocument:
    """
    Document with embedded vector for storage in vector_documents table.
    
    This represents a parsed document that has been vectorized (embedded) using
    an embedding model. The embedding is a numerical representation of the content
    and is stored in PostgreSQL for semantic similarity searches.
    
    Attributes:
        doc_type: Type of document (e.g., SIGNAL, STATE_MACHINE, TOOL_SPEC)
        name: Human-readable name/title of the document
        description: Summary or brief description of document content
        content: Full text content of the document to be embedded
        metadata: Dictionary of structured metadata about the document
        embedding: Vector embedding (1536 dimensions for text-embedding-3-small)
        semantic_content_length: Length in characters of the semantic content used for embedding
        source_file: Optional path to source file for traceability
    """
    doc_type: str
    name: str
    description: str
    content: str
    metadata: dict
    embedding: List[float]
    semantic_content_length: int = 0
    source_file: Optional[str] = None


class OpenAIEmbedder:
    """
    Wrapper around OpenAI embedding API.
    
    Handles generation of text embeddings using OpenAI's text-embedding-3-small
    model. Embeddings are normalized using L2 normalization for better semantic
    similarity comparisons. The 1536-dimension embeddings are compatible with
    pgvector indexes.
    """
    
    MODEL = "text-embedding-3-small"
    MAX_CHARS = 8191  # Safe limit for OpenAI embeddings (tokens ~= chars/4)
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize OpenAI embedder.
        
        Args:
            api_key: OpenAI API key string. If None, uses OPENAI_API_KEY env var.
                    The environment variable is checked by OpenAI client.
        
        Raises:
            Exception: If API key is missing or invalid
        """
        if api_key:
            openai.api_key = api_key
        self.client = openai.OpenAI()
        logger.info(f"OpenAIEmbedder initialized with model {self.MODEL}")
    
    def embed_text(self, text: str) -> List[float]:
        """
        Generate embedding for text using OpenAI API.
        
        Creates a single embedding vector for the provided text. The text is sent
        to OpenAI's API and returns a normalized 1536-dimensional vector suitable
        for semantic similarity searches in pgvector.
        
        If text exceeds MAX_CHARS, it is truncated with a warning logged.
        
        Args:
            text: The text content to embed. Will be truncated if too long.
            
        Returns:
            List of 1536 floats representing the L2-normalized text embedding
            
        Raises:
            Exception: If API call fails (network error, auth error, rate limit, etc)
        """
        try:
            # Truncate if necessary
            if len(text) > self.MAX_CHARS:
                logger.warning(f"Text exceeds {self.MAX_CHARS} characters, truncating")
                text = text[:self.MAX_CHARS]
            
            response = self.client.embeddings.create(
                model=self.MODEL,
                input=text
            )
            
            # Normalize embedding using L2 norm
            embedding = np.array(response.data[0].embedding, dtype=np.float32)
            embedding /= np.linalg.norm(embedding)
            
            logger.debug(f"Generated and normalized embedding for text (length={len(text)})")
            return embedding.tolist()
        except Exception as e:
            logger.error(f"Failed to embed text: {e}")
            raise
    
    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts efficiently.
        
        Sends multiple texts in a single API call for better performance than
        calling embed_text repeatedly. The API processes them in parallel and
        returns embeddings in the same order as the input. All embeddings are
        L2-normalized.
        
        If any text exceeds MAX_CHARS, it is truncated with a warning logged.
        
        Args:
            texts: List of text strings to embed
            
        Returns:
            List of L2-normalized embedding vectors, one per input text.
            Each embedding is a list of 1536 floats.
            
        Raises:
            Exception: If API call fails (network error, auth error, rate limit, etc)
        """
        try:
            # Truncate texts if necessary
            truncated_texts = []
            for text in texts:
                if len(text) > self.MAX_CHARS:
                    logger.warning(f"Text exceeds {self.MAX_CHARS} characters, truncating")
                    truncated_texts.append(text[:self.MAX_CHARS])
                else:
                    truncated_texts.append(text)
            
            response = self.client.embeddings.create(
                model=self.MODEL,
                input=truncated_texts
            )
            
            # Sort by index to ensure correct order (API may return out of order)
            sorted_data = sorted(response.data, key=lambda x: x.index)
            
            # Normalize each embedding using L2 norm
            embeddings = []
            for item in sorted_data:
                embedding = np.array(item.embedding, dtype=np.float32)
                embedding /= np.linalg.norm(embedding)
                embeddings.append(embedding.tolist())
            
            logger.debug(f"Generated and normalized {len(embeddings)} embeddings via batch API")
            return embeddings
        except Exception as e:
            logger.error(f"Failed to embed batch: {e}")
            raise


class VectorizerService:
    """
    Orchestrates the vectorization of Document objects.
    
    Takes parsed Document objects and generates vector embeddings for them using
    the OpenAI embedding API. Handles both single and batch vectorization for
    efficiency. The resulting VectorDocument objects are ready for storage in
    the vector database.
    """
    
    def __init__(self, embedder: Optional[OpenAIEmbedder] = None):
        """
        Initialize vectorizer service.
        
        Args:
            embedder: Optional OpenAIEmbedder instance. If not provided, creates
                     a new instance with default configuration.
        """
        self.embedder = embedder or OpenAIEmbedder()
        logger.info("VectorizerService initialized")
    
    def _prepare_semantic_content(self, doc: Document) -> str:
        """
        Prepare semantically rich content for embedding.
        
        Combines document name, description, metadata, and content into a single
        semantically dense text block. This enriches the embedding with context
        about what the document is, how it's used, and what it relates to.
        
        Format:
            Name: {name}
            Type: {doc_type}
            Description: {description}
            Metadata: {metadata_json}
            Content:
            {content}
        
        Args:
            doc: Document to prepare
            
        Returns:
            Combined semantic text suitable for embedding
        """
        import json
        
        # Start with document identity
        semantic_text = f"Name: {doc.name}\n"
        semantic_text += f"Type: {doc.doc_type.value}\n"
        semantic_text += f"Description: {doc.description}\n"
        
        # Add metadata as context (explains relationships, behavior, constraints)
        if doc.metadata:
            semantic_text += f"Metadata:\n{json.dumps(doc.metadata, indent=2)}\n"
        
        # Add the main content
        semantic_text += f"Content:\n{doc.content}"
        
        return semantic_text
    
    def vectorize_document(self, doc: Document) -> VectorDocument:
        """
        Convert a single Document to a VectorDocument with embedding.
        
        Takes a parsed Document and generates an embedding for its semantically
        enriched content (combining name, description, metadata, and content).
        This creates a VectorDocument ready for database insertion.
        
        The enriched content ensures embeddings capture:
        - What the document is (name, type, description)
        - How it's used (metadata, relationships)
        - What it does (content, implementation details)
        
        Args:
            doc: Document object to vectorize (must have doc_type, name,
                description, content, and metadata fields)
            
        Returns:
            VectorDocument with generated embedding vector based on
            semantically enriched content
            
        Raises:
            Exception: If embedding generation fails (API error, network, etc)
        """
        try:
            # Prepare semantically rich content for embedding
            # This turns a 100-char content into 700-1000+ chars of context
            semantic_content = self._prepare_semantic_content(doc)
            semantic_content_length = len(semantic_content)
            
            # Generate embedding from enriched semantic content
            embedding = self.embedder.embed_text(semantic_content)
            
            # Create vector document with embedding
            # Note: Store original content in vector_doc for retrieval,
            # but embedding was generated from enriched content for better semantics
            vector_doc = VectorDocument(
                doc_type=doc.doc_type.value,
                name=doc.name,
                description=doc.description,
                content=doc.content,  # Original content for retrieval
                metadata=doc.metadata or {},
                embedding=embedding,  # Embedding from semantically rich text
                semantic_content_length=semantic_content_length,  # Track enrichment size
                source_file=doc.source_file
            )
            
            logger.info(f"Vectorized document: {doc.name} (semantic content: {semantic_content_length} chars)")
            return vector_doc
        
        except Exception as e:
            logger.error(f"Failed to vectorize document {doc.name}: {e}")
            raise
    
    def vectorize_documents(self, documents: List[Document]) -> List[VectorDocument]:
        """
        Convert multiple Documents to VectorDocuments with embeddings.
        
        Uses OpenAI's batch embedding API for efficiency when processing
        multiple documents. All embeddings are generated from semantically
        enriched content in a single API call.
        
        Each document's embedding is generated from a composite of:
        - Document name and type (identity)
        - Description and metadata (context about usage and relationships)
        - Full content (implementation details)
        
        Args:
            documents: List of Document objects to vectorize
            
        Returns:
            List of VectorDocument objects with generated embeddings based
            on semantically enriched content
            
        Raises:
            Exception: If embedding generation fails (API error, network, etc)
        """
        if not documents:
            logger.info("No documents to vectorize")
            return []
        
        logger.info(f"Vectorizing {len(documents)} documents in batch mode")
        
        try:
            # Prepare all documents with semantically enriched content
            # This enriches short documents with context about their purpose,
            # relationships, and usage patterns for better semantic matching
            semantic_contents = [
                self._prepare_semantic_content(doc) for doc in documents
            ]
            semantic_lengths = [len(sc) for sc in semantic_contents]
            
            # Get all embeddings in one batch call for efficiency
            # This generates vectors from the enriched semantic content
            embeddings = self.embedder.embed_batch(semantic_contents)
            
            # Create vector documents pairing each doc with its embedding
            # Note: Original content is stored for retrieval, but embedding
            # was generated from semantically enriched content
            vector_docs = []
            for doc, embedding, semantic_length in zip(documents, embeddings, semantic_lengths):
                vector_doc = VectorDocument(
                    doc_type=doc.doc_type.value,
                    name=doc.name,
                    description=doc.description,
                    content=doc.content,  # Original content for retrieval
                    metadata=doc.metadata or {},
                    embedding=embedding,  # Embedding from enriched content
                    semantic_content_length=semantic_length,  # Track enrichment size
                    source_file=doc.source_file
                )
                vector_docs.append(vector_doc)
            
            logger.info(f"Successfully vectorized {len(vector_docs)} documents (enriched semantic content)")
            return vector_docs
        
        except Exception as e:
            logger.error(f"Failed to vectorize batch: {e}")
            raise

