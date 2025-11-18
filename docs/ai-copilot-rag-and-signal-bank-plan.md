# AI Copilot RAG Integration and Signal Bank Plan

## Executive Summary

This document outlines a strategy to enhance the AI Copilot's accuracy, responsiveness, and context awareness by:
1. Migrating context and prompt instructions into a vector database with RAG (Retrieval-Augmented Generation)
2. Integrating the signal bank for reference and generation
3. Improving agent performance across all workflow states

## Current State

### Workflow Architecture
The agent follows a multi-stage state machine defined in `strategy_creation_workflow.json`:

**Key States:**
- `collect_user_input` → `plan_signals` → `generate_signal` → `validate_signal` → `signal_validation` → `assemble_package` → `request_backtest` → `backtest_results` → `persist` → `done`

**Critical Transitions:**
- `collect_user_input` needs: asset, timeframe, strategy gist
- `clarify` asks max 3 questions to fill gaps
- `plan_signals` derives required rules
- `generate_signal` produces function + META
- `validate_signal` runs backend checks

### Current Context Distribution
- `strategy_schema.json` - Strategy structure template
- `example_bundle.txt` - Example signals and strategies
- `tool_spec.json` - MCP tool definitions
- `signal_spec.json` - Signal generation contract
- `threshold_spec.json` - Backtest performance thresholds

### Problems with Static Context
1. **Token Inefficiency**: Full context sent with each message kills token budget
2. **Context Decay**: Agent loses awareness of available signals across long conversations
3. **Update Friction**: Adding new signals requires manual context regeneration
4. **Lack of Semantic Search**: Agent can't efficiently find similar signals or strategies
5. **Poor Signal Discovery**: Agent doesn't know which signals exist or their capabilities
6. **No Cross-Reference**: Links between strategies, signals, and examples are implicit

## Proposed Solution: RAG + Vector DB Architecture

### Phase 1: Vector DB Setup (Short-term)

#### 1.1 Vector Database Selection

**Option A: PostgreSQL pgvector (Recommended for this project)**
- Why: We already use PostgreSQL, minimal infrastructure change
- Pros: Native JSONB + vector support, single DB, no new services
- Cons: Slightly lower performance than specialized DBs (Weaviate, Pinecone)
- Cost: Free (already running)

**Option B: Weaviate (Enterprise option)**
- Why: Purpose-built for semantic search, better performance at scale
- Pros: Optimized for embeddings, graphql API, multi-modal
- Cons: New infrastructure, Docker resource overhead
- Cost: Free (self-hosted)

**Recommendation: Start with pgvector, migrate to Weaviate if needed**

#### 1.2 Schema Design

Add to PostgreSQL:
```sql
CREATE TABLE vector_documents (
    id SERIAL PRIMARY KEY,
    doc_type VARCHAR(50),  -- 'signal', 'strategy', 'indicator', 'spec', 'example'
    domain VARCHAR(50),    -- 'entry', 'exit', 'mean_reversion', 'momentum', etc
    name VARCHAR(255),
    description TEXT,
    content TEXT,          -- Full code/JSON
    metadata JSONB,        -- signal_name, category, params, etc
    embedding vector(1536), -- OpenAI ada-002 (1536 dims)
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    source_file VARCHAR(255) -- for audit trail
);

CREATE INDEX ON vector_documents USING ivfflat (embedding vector_cosine_ops);
```

#### 1.3 Embedding Strategy

Use OpenAI's `text-embedding-3-small` (or 3-large for higher accuracy):
- Cost: $0.00002/1K tokens (cheap!)
- Dims: 1536 for small, 3072 for large
- Latency: 50-200ms per document

**Document Chunks:**
- Signal definitions: 1 chunk per signal (code + metadata)
- Strategies: 1 chunk per example strategy
- Specs: Split by section (signal_spec.json → "parameters", "decorators", "return_types")
- Prompts: Split by state (workflow.json → "clarify state", "generate_signal state", etc)

### Phase 2: Signal Bank Integration

#### 2.1 Signal Bank Structure

**Option A: File-based with Vector Indexing (Current + Vector layer)**
```
signals/
  entry/
    sma_cross.py + sma_cross.json
    rsi_oversold.py + rsi_oversold.json
    ...
  exit/
    take_profit.py + take_profit.json
    ...
```

**Index in vector DB:**
```json
{
  "doc_type": "signal",
  "domain": "entry",
  "name": "sma_cross",
  "description": "Crossover strategy using fast and slow SMAs",
  "content": "[python function code]",
  "metadata": {
    "required_params": ["fast", "slow"],
    "required_columns": ["Close"],
    "min_history": 50,
    "return_type": "bool"
  }
}
```

**Option B: Fully Vectorized with Direct Query**
- Store signals in vector DB only
- Access via semantic search: "I need an entry signal for mean reversion"
- Pros: Centralized, easier to query
- Cons: Requires migration, need backup mechanism

**Recommendation: Hybrid - Files for version control, Vector DB for discovery**

#### 2.2 Available Signals Inventory

Currently available signals (from `/src/MangroveApp/domains/indicators/signals.py`):
- `is_above_sma` - Price > SMA
- `is_below_sma` - Price < SMA
- `sma_cross_above` - Fast SMA crosses above slow SMA
- `sma_cross_below` - Fast SMA crosses below slow SMA
- `rsi_above_threshold` - RSI > threshold
- `rsi_below_threshold` - RSI < threshold
- ... (11 total signals currently)

**Vector Index Schema for Signals:**
```json
{
  "doc_type": "signal",
  "domain": "entry|exit",
  "category": "momentum|mean_reversion|support_resistance|trend",
  "name": "is_above_sma",
  "description": "Checks if current price is above SMA of given period",
  "usage_example": "Entry when price breaks above 20-period SMA",
  "content": "[full python code]",
  "metadata": {
    "function_name": "is_above_sma",
    "params": [
      {"name": "period", "type": "int", "default": 20, "description": "SMA lookback period"}
    ],
    "required_columns": ["Close"],
    "min_history": 20,
    "complexity": "low",
    "accuracy": "high"
  },
  "source_file": "signals/entry/is_above_sma.py"
}
```

### Phase 3: RAG Query Pipeline

#### 3.1 Context Injection Points

**State 1: `collect_user_input` → `clarify`**
```
User: "I want a mean reversion strategy on BTC 15min"

RAG Query:
  Search: "mean reversion entry signal BTC 15min"
  Return: Top 3 relevant signals (e.g., rsi_oversold, bollinger_lower, etc)

State Response:
  "I found these entry signals that work with mean reversion: RSI oversold, 
   Bollinger Band bounce, Price below SMA. Which approach interests you?"
```

**State 2: `clarify` → Refined selection**
```
User: "Use RSI, 15min bars, enter when oversold (30), exit when overbought (70)"

RAG Queries:
  1. Search: "RSI entry signal oversold"
  2. Search: "RSI exit signal overbought"
  3. Search: "15min timeframe strategy examples"

Response:
  "Perfect. I'll use rsi_oversold for entry and rsi_overbought for exit.
   Here's an example 15min mean reversion strategy..."
```

**State 3: `generate_signal` → Create new signal**
```
User: "Create a signal for MACD crossover entry"

RAG Queries:
  1. Search: "MACD indicator implementation"
  2. Search: "Crossover entry signal example"
  3. Search: "How to calculate MACD in pandas"

State Response:
  Uses retrieved examples as templates for code generation,
  ensures consistency with existing signal patterns
```

**State 4: `validate_signal` → Backend checks**
```
Generated Signal Validation:

RAG Query: "signal validation requirements"
Response: 
  - Decorator syntax (@RuleRegistry.register)
  - Parameter typing (explicit types)
  - Return bool, not float/int
  - META schema compliance
  - Example of valid signal structure

Agent uses retrieved validation spec to verify generated code
```

#### 3.2 Semantic Search Queries

**Example Queries and Retrieval:**

| User Intent | RAG Query | Retrieved Docs |
|---|---|---|
| "Entry on price bounce" | momentum entry signal support | `sma_cross_above`, `price_above_low` |
| "Exit at profit target" | take profit exit strategy | `fixed_percent_profit`, `rsi_overbought` |
| "Mean reversion RSI" | mean reversion RSI entry | `rsi_oversold`, `rsi_extreme` |
| "MACD strategy" | MACD crossover signal | Example bundle MACD if available |
| "Bollinger Bands" | Bollinger Band signal entry | `bb_lower_band`, `bb_squeeze` |

### Phase 4: Implementation Timeline

#### Month 1: Foundation
- [ ] Add pgvector extension to PostgreSQL
- [ ] Create `vector_documents` table
- [ ] Build document ingestion pipeline
- [ ] Index existing signals (11 current signals)
- [ ] Index spec documents (strategy_schema, signal_spec, etc)

#### Month 2: RAG Integration
- [ ] Implement embedding generation (OpenAI API)
- [ ] Build vector search utilities
- [ ] Integrate RAG into `collect_user_input` state
- [ ] Test retrieval quality
- [ ] Add logging for retrieval performance

#### Month 3: Agent Enhancement
- [ ] Update state prompts to reference RAG results
- [ ] Implement semantic feedback loop
- [ ] Add signal availability awareness to `plan_signals`
- [ ] Performance tuning and caching

#### Month 4: Production Hardening
- [ ] Batch embedding updates
- [ ] Add reranking for top-K results
- [ ] Fallback mechanisms for vector DB failures
- [ ] Monitoring and analytics

## Vector Store Content Breakdown

### 1. Specifications (180 documents)
- `signal_spec.json` (split by section)
- `strategy_schema.json` (split by property)
- `tool_spec.json` (split by tool)
- `threshold_spec.json` (split by metric)

### 2. Signals (50+ documents)
- All Python signal files
- All JSON metadata files
- Example usage patterns per signal

### 3. Strategies (20+ documents)
- Example strategies from `example_bundle.txt`
- Historical backtest results
- Strategy templates

### 4. Prompts (15+ documents)
- State-specific instructions from workflow.json
- Clarification patterns
- Generation guidelines

### 5. Context (10+ documents)
- API documentation
- Indicator definitions
- Risk management guidelines

**Total: ~275 documents, ~2-3MB embeddings**

## Code Storage Strategy

### Option 1: Code in Vector DB (Recommended)
**Pros:**
- Single source of truth
- Versioning via vector metadata
- Easy search and retrieval
- Audit trail built-in

**Cons:**
- Code editing requires re-embedding
- Less IDE-friendly
- Need careful backups

**Implementation:**
```python
def index_signal(signal_name: str, py_path: str, json_path: str):
    """Index a signal file pair"""
    py_content = read_file(py_path)
    json_content = read_file(json_path)
    
    combined_text = f"""
    Signal: {signal_name}
    
    Python Implementation:
    {py_content}
    
    Metadata:
    {json_content}
    """
    
    embedding = get_embedding(combined_text)
    store_in_vector_db(embedding, combined_text, metadata={
        'type': 'signal',
        'name': signal_name,
        'py_file': py_path,
        'json_file': json_path
    })
```

### Option 2: References + File System (Current + Search)
**Pros:**
- File system as source of truth
- IDE-friendly
- Easier version control
- Less database coupling

**Cons:**
- Search needs to reference files
- Duplication of content
- Harder to version metadata

**Implementation:**
```python
def index_signal_reference(signal_name: str, py_path: str):
    """Index only metadata, reference files"""
    py_content = read_file(py_path)  # For embedding context
    
    metadata = {
        'name': signal_name,
        'file_path': py_path,
        'description': extract_docstring(py_content),
        'params': extract_signature(py_content),
        'created_at': file_mtime(py_path)
    }
    
    embedding = get_embedding(metadata['description'])
    store_in_vector_db(embedding, metadata, 
        metadata={'type': 'signal_ref'})
```

**Recommendation: Hybrid - Store full content for accurate search, but maintain file system as source of truth with periodic sync**

## RAG Quality Metrics

### Retrieval Metrics
- **Precision**: Of top-K results, how many are relevant?
- **Recall**: Of all relevant signals, how many are in top-K?
- **MRR (Mean Reciprocal Rank)**: Is the most relevant result ranked first?

### Example Targets
- Precision@3: > 80% (at least 2/3 results are relevant)
- Recall@5: > 90% (find >90% of relevant signals)
- MRR: > 0.8 (most relevant usually in top-1 or top-2)

### Testing Queries
```
# Should retrieve mean reversion signals
"oversold entry point"
→ Should return: rsi_oversold, price_below_sma, bb_lower_band

# Should retrieve exit signals
"take profit exit" 
→ Should return: rsi_overbought, price_above_sma, fixed_percent_profit

# Should retrieve momentum signals
"price breakout above resistance"
→ Should return: sma_cross_above, price_above_sma, momentum_indicators

# Should retrieve specific implementations
"MACD crossover"
→ Should return: MACD-related signals if available, else generic crossover patterns
```

## Risk Mitigation

### Embedding Failure
- **Risk**: OpenAI API down, embedding generation fails
- **Mitigation**: Cache all embeddings, fallback to keyword search
- **Fallback**: Simple text search on description + metadata

### Stale Signals
- **Risk**: Signal changes but vector DB not updated
- **Mitigation**: Sync on file modification, periodic reindex
- **Monitor**: Track last-updated timestamp per signal

### Poor Retrieval Quality
- **Risk**: Agent gets irrelevant signals, generates bad strategies
- **Mitigation**: Multi-stage filtering, reranking, human feedback loop
- **Monitoring**: Log all RAG queries and results, track hit/miss rate

### Hallucinated Signals
- **Risk**: Agent claims signal exists but it doesn't
- **Mitigation**: Validate signal name against actual files before using
- **Fallback**: If signal not found, offer alternatives from retrieval

## Integration Points in Workflow

### Affected States

**State 1: `collect_user_input` - Awareness Phase**
```
Current: Parse user input, determine if info sufficient
Enhanced: 
  - Perform RAG search on strategy_type/indicators mentioned
  - Inform user about available similar signals
  - Guide toward realistic strategy configs
```

**State 2: `clarify` - Discovery Phase**
```
Current: Ask 3 max questions
Enhanced:
  - Use RAG to suggest signal combinations
  - Show examples of similar strategies
  - Validate user requests against available signals
```

**State 3: `plan_signals` - Planning Phase**
```
Current: Identify rules_needed
Enhanced:
  - Search vector DB for each rule_name
  - Verify signals exist before planning
  - Suggest alternatives if signal unavailable
```

**State 4: `generate_signal` - Generation Phase**
```
Current: Generate signal code
Enhanced:
  - Retrieve similar signals as templates
  - Use spec examples from vector DB
  - Ensure consistency with existing patterns
```

**State 5: `validate_signal` - Validation Phase**
```
Current: Backend validation checks
Enhanced:
  - Reference validation spec from vector DB
  - Compare generated code against examples
  - Suggest fixes based on retrieval patterns
```

## Performance Considerations

### Query Latency
- Vector search: 50-200ms (acceptable for single query)
- Multiple queries (3-5 per state): 150ms-1s total
- **Acceptable**: Up to 1s for better quality

### Token Efficiency
- Without RAG: Full context ~15K tokens
- With RAG: Relevant snippets ~3K tokens
- **Savings**: ~80% reduction in context tokens

### Embedding Costs
- 275 documents @ 1000 avg tokens each = 275K tokens
- Initial indexing: $0.005 (one-time)
- Monthly updates: $0.002 (10 new signals/month)
- **Cost**: Negligible (~$0.01/month)

## Success Criteria

1. **Accuracy**: Agent correctly identifies available signals >90% of time
2. **Relevance**: User-requested signals match retrieved signals >85% of time
3. **Token Efficiency**: Context tokens reduced by >70%
4. **Latency**: Retrieval adds <1s to response time
5. **Coverage**: >95% of signals discoverable via semantic search
6. **Maintainability**: New signal indexing < 1 minute

## Next Steps

1. **Immediate (This Week)**
   - Review this plan with team
   - Decision: pgvector vs Weaviate
   - Identify first 10 signals for pilot

2. **Short-term (Next Sprint)**
   - Implement vector store setup
   - Create document ingestion pipeline
   - Index existing signals and specs

3. **Medium-term (Next 2 Sprints)**
   - Integrate RAG into collect_user_input state
   - Add RAG logging and monitoring
   - Test and tune retrieval quality

4. **Long-term (Production)**
   - Full workflow integration
   - Performance optimization
   - Scale to all signals and strategies

