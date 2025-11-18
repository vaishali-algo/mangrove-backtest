"""
RAG (Retrieval-Augmented Generation) domain module.

Handles document ingestion, vector storage, and semantic search for the AI Copilot.
"""

from .document_ingestion import (
    DocumentType,
    Document,
    SignalParser,
    ToolSpecParser,
    SignalSpecParser,
    StrategyValidationSpecParser,
    ThresholdSpecParser,
    StateMachineParser,
    StateParser,
    MetadataExtractor,
    DocumentIngestionService,
)

from .vectorization import (
    VectorDocument,
    OpenAIEmbedder,
    VectorizerService,
)

from .vector_db import (
    VectorDocumentRepository,
    init_vector_db,
)

from .query_embedding import (
    QueryEmbedder,
)

from .rag_service import (
    RAGRetrievalService,
)

__all__ = [
    "DocumentType",
    "Document",
    "SignalParser",
    "ToolSpecParser",
    "SignalSpecParser",
    "StrategyValidationSpecParser",
    "ThresholdSpecParser",
    "StateMachineParser",
    "StateParser",
    "MetadataExtractor",
    "DocumentIngestionService",
    "VectorDocument",
    "OpenAIEmbedder",
    "VectorizerService",
    "VectorDocumentRepository",
    "init_vector_db",
    "QueryEmbedder",
    "RAGRetrievalService",
]

