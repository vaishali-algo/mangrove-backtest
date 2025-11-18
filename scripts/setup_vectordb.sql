-- ============================================================================
-- Vector Database Setup for RAG Integration
-- ============================================================================
-- 
-- This script sets up pgvector extension and vector_documents table for
-- Retrieval-Augmented Generation (RAG) functionality in the AI Copilot.
--
-- Prerequisites:
-- - PostgreSQL 12+
-- - pgvector extension (https://github.com/pgvector/pgvector)
--
-- ============================================================================

-- Enable pgvector extension for vector similarity search
-- This requires the pgvector/pgvector Docker image or pgvector compiled into PostgreSQL
CREATE EXTENSION IF NOT EXISTS vector;

-- Verify extension loaded
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_extension WHERE extname = 'vector'
    ) THEN
        RAISE WARNING 'pgvector extension not available. Vector functionality disabled.';
    END IF;
END $$;

-- Create vector_documents table for storing embeddings and their associated content
CREATE TABLE IF NOT EXISTS vector_documents (
    id SERIAL PRIMARY KEY,
    
    -- Document classification and organization
    doc_type VARCHAR(50) NOT NULL,        -- Type: signal, strategy, indicator, spec, example, prompt
    domain VARCHAR(50),                    -- Domain: entry, exit, mean_reversion, momentum, trend, etc
    
    -- Document metadata
    name VARCHAR(255) NOT NULL,            -- Name or identifier for the document
    description TEXT,                      -- Human-readable description
    
    -- Document content
    content TEXT,                          -- Full content (Python code, JSON, markdown, etc)
    metadata JSONB,                        -- Additional structured metadata (params, complexity, etc)
    
    -- Vector embedding (OpenAI text-embedding-3-small: 1536 dimensions)
    embedding vector(1536),                -- Dense vector for semantic search
    semantic_content_length INTEGER DEFAULT 0,  -- Character count of semantic content used for embedding
    
    -- Timestamps for audit trail
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    
    -- Source tracking for version control and auditing
    source_file VARCHAR(255),              -- File path where document originated
    
    -- Constraints
    CONSTRAINT valid_doc_type CHECK (
        doc_type IN (
            'signal',                    -- Trading signal definitions
            'strategy',                  -- Strategy templates and examples
            'indicator',                 -- Technical indicator definitions
            'spec',                      -- Specification documents (schema, validation rules)
            'example',                   -- Example implementations
            'prompt',                    -- LLM prompts for workflow states
            'state',                     -- Individual state definitions (collect_user_input, plan_signals, etc)
            'state_machine',             -- State machine workflow definition
            'agent_profile',             -- Agent system prompt and behavioral guidelines
            'tool_spec',                 -- MCP tool specifications
            'signal_spec',               -- Signal generation specifications
            'strategy_validation_spec',  -- Strategy validation rules
            'threshold_spec'             -- Backtest performance thresholds
        )
    ),
    CONSTRAINT embedding_not_null_if_indexed CHECK (
        embedding IS NOT NULL  -- Embeddings required for search
    )
);

-- Create HNSW index for fast approximate nearest neighbor search
-- HNSW (Hierarchical Navigable Small Worlds) is optimized for high-dimensional vectors
-- m parameter controls number of connections per element (default 16)
-- ef_construction controls search width during construction (default 64)
CREATE INDEX IF NOT EXISTS idx_vector_documents_embedding 
    ON vector_documents USING hnsw (embedding vector_cosine_ops) 
    WITH (m = 16, ef_construction = 64);

-- Supporting indexes for common query patterns
CREATE INDEX IF NOT EXISTS idx_vector_documents_doc_type 
    ON vector_documents(doc_type);

CREATE INDEX IF NOT EXISTS idx_vector_documents_domain 
    ON vector_documents(domain)
    WHERE domain IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_vector_documents_name 
    ON vector_documents(name);

-- Composite index for common filter combinations
CREATE INDEX IF NOT EXISTS idx_vector_documents_type_domain 
    ON vector_documents(doc_type, domain)
    WHERE domain IS NOT NULL;

-- ============================================================================
-- Helper Functions
-- ============================================================================

-- Function to search for similar documents by vector
CREATE OR REPLACE FUNCTION search_similar_documents(
    query_embedding vector(1536),
    similarity_threshold float8 DEFAULT 0.5,
    max_results int DEFAULT 10,
    filter_doc_type VARCHAR(50) DEFAULT NULL,
    filter_domain VARCHAR(50) DEFAULT NULL
)
RETURNS TABLE (
    id int,
    doc_type varchar,
    domain varchar,
    name varchar,
    description text,
    similarity float8,
    source_file varchar
)
LANGUAGE SQL
STABLE
AS $$
    SELECT 
        vd.id,
        vd.doc_type,
        vd.domain,
        vd.name,
        vd.description,
        (vd.embedding <=> query_embedding) AS similarity,
        vd.source_file
    FROM vector_documents vd
    WHERE 
        (filter_doc_type IS NULL OR vd.doc_type = filter_doc_type)
        AND (filter_domain IS NULL OR vd.domain = filter_domain)
        AND vd.embedding IS NOT NULL
    ORDER BY vd.embedding <=> query_embedding  -- Cosine distance (operator <=>)
    LIMIT max_results;
$$;

-- ============================================================================
-- Comments for Documentation
-- ============================================================================

COMMENT ON TABLE vector_documents IS 
    'Stores documents with vector embeddings for RAG (Retrieval-Augmented Generation). '
    'Each document represents a signal definition, strategy example, specification, or prompt. '
    'Embeddings are generated using OpenAI text-embedding-3-large (3072 dimensions).';

COMMENT ON COLUMN vector_documents.doc_type IS 
    'Document type classification: signal, strategy, indicator, spec, example, prompt. '
    'Used for filtering and organizing retrieval results.';

COMMENT ON COLUMN vector_documents.domain IS 
    'Strategy domain classification: entry, exit, mean_reversion, momentum, trend, etc. '
    'Enables domain-specific retrieval and categorization.';

COMMENT ON COLUMN vector_documents.embedding IS 
    'Dense vector embedding generated by OpenAI text-embedding-3-small. '
    '1536 dimensions. Used for semantic similarity search via cosine distance.';

COMMENT ON COLUMN vector_documents.source_file IS 
    'Original file path or source URL. Used for audit trail and reindexing.';

COMMENT ON COLUMN vector_documents.semantic_content_length IS 
    'Character count of the semantically enriched content used to generate the embedding. '
    'Tracks the size of enriched content (name + type + description + metadata + content) '
    'to verify embeddings were created from enriched context, not just raw content.';

COMMENT ON FUNCTION search_similar_documents IS 
    'Find documents similar to a query vector using cosine similarity. '
    'Returns top N most similar documents, optionally filtered by doc_type and domain.';

