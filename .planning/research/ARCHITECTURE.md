# Architecture Research

**Domain:** Local-first RAG-based market intelligence tool
**Researched:** 2026-03-14
**Confidence:** HIGH (core RAG patterns), MEDIUM (blend ratio implementation), HIGH (component structure)

## Standard Architecture

### System Overview

```
┌──────────────────────────────────────────────────────────────────────┐
│                         Interface Layer                               │
│  ┌─────────────────────────┐   ┌────────────────────────────────┐    │
│  │     Web Dashboard       │   │         Python SDK             │    │
│  │  (React + FastAPI)      │   │  (thin wrapper over core lib)  │    │
│  └────────────┬────────────┘   └──────────────┬─────────────────┘    │
└───────────────┼──────────────────────────────┼──────────────────────┘
                │                              │
                ▼                              ▼
┌──────────────────────────────────────────────────────────────────────┐
│                      Orchestration Layer                              │
│  ┌───────────────────────────────────────────────────────────────┐   │
│  │                    Query Orchestrator                          │   │
│  │  - Reads blend ratio (alpha) from user session                │   │
│  │  - Injects company identity pin as immutable system context   │   │
│  │  - Routes to retrieval engine, calls LLM, assembles report    │   │
│  └───────────────────────────┬───────────────────────────────────┘   │
└──────────────────────────────┼───────────────────────────────────────┘
                               │
          ┌────────────────────┼──────────────────────┐
          ▼                    ▼                       ▼
┌──────────────────┐  ┌─────────────────┐  ┌──────────────────────┐
│  Internal RAG    │  │  Market RAG     │  │  Company Identity    │
│  Retriever       │  │  Retriever      │  │  Pin Builder         │
│                  │  │                 │  │                      │
│  (user docs)     │  │  (market data)  │  │  (auto-summarizer)   │
└────────┬─────────┘  └────────┬────────┘  └──────────┬───────────┘
         │                     │                        │
         ▼                     ▼                        ▼
┌──────────────────────────────────────────────────────────────────────┐
│                        Storage Layer                                  │
│  ┌───────────────────┐  ┌────────────────────┐  ┌─────────────────┐  │
│  │  Internal Vector  │  │  Market Vector     │  │  Identity Store │  │
│  │  Store (ChromaDB) │  │  Store (ChromaDB)  │  │  (JSON/SQLite)  │  │
│  └───────────────────┘  └────────────────────┘  └─────────────────┘  │
└──────────────────────────────────────────────────────────────────────┘
                               ▲
          ┌────────────────────┼──────────────────────┐
          │                    │                       │
┌─────────┴──────────┐  ┌──────┴───────────┐  ┌───────┴──────────────┐
│  Document Ingestion │  │  Market Fetcher  │  │  Identity Generator  │
│  Pipeline           │  │  Pipeline        │  │                      │
│  (PDF, XLSX, etc.)  │  │  (news/SEC/etc.) │  │  (LLM-assisted)     │
└────────────────────┘  └──────────────────┘  └──────────────────────┘
```

### Component Responsibilities

| Component | Responsibility | Typical Implementation |
|-----------|----------------|------------------------|
| Web Dashboard | Primary user interface: document upload, blend slider, question input, report display | React + FastAPI (streaming via SSE) |
| Python SDK | Developer-facing thin wrapper exposing same orchestration API | Python package wrapping core library |
| Query Orchestrator | Reads alpha (blend ratio), assembles retrieval results, injects identity pin, calls LLM | LangChain or LlamaIndex pipeline |
| Internal RAG Retriever | Embeds and retrieves chunks from user's uploaded documents | ChromaDB + sentence-transformers |
| Market RAG Retriever | Embeds and retrieves chunks from fetched market data | ChromaDB + sentence-transformers |
| Score Fusion Engine | Combines internal + market chunks using alpha-weighted score fusion | Custom Python module |
| Company Identity Pin Builder | Auto-generates structured summary of company from uploaded docs | LLM-assisted summarizer |
| Document Ingestion Pipeline | Parses PDFs, spreadsheets, HTML into chunks, embeds, stores | Unstructured.io + LangChain loaders |
| Market Fetcher Pipeline | Fetches news, SEC filings, Reddit sentiment, Google Trends, RSS | Scheduled async fetchers (httpx, PRAW, yfinance) |
| Identity Store | Persists the reviewed company identity summary | SQLite or JSON file (local) |

## Recommended Project Structure

```
market_trend_analyzer/
├── core/                        # Framework-agnostic core library (used by SDK + backend)
│   ├── ingestion/               # Document ingestion pipeline
│   │   ├── loaders.py           # PDF, XLSX, DOCX, HTML loaders (Unstructured.io)
│   │   ├── chunker.py           # Chunking strategies (by_title, fixed-size)
│   │   └── embedder.py          # Embedding wrapper (sentence-transformers)
│   ├── fetchers/                # External market data fetchers
│   │   ├── base.py              # Abstract Fetcher base class
│   │   ├── news.py              # News APIs (NewsAPI, Finnhub, RSS)
│   │   ├── sec.py               # SEC EDGAR XBRL / Finnhub filings
│   │   ├── reddit.py            # PRAW-based Reddit sentiment
│   │   ├── trends.py            # Google Trends via pytrends
│   │   └── stocks.py            # yfinance / Alpha Vantage
│   ├── store/                   # Vector store abstraction
│   │   ├── base.py              # Abstract VectorStore interface
│   │   ├── chroma.py            # ChromaDB implementation
│   │   └── identity.py          # Company identity persistence (SQLite)
│   ├── retrieval/               # Retrieval + blend logic
│   │   ├── internal_retriever.py
│   │   ├── market_retriever.py
│   │   └── score_fusion.py      # Alpha-weighted fusion (core blend mechanism)
│   ├── identity/                # Company identity pin system
│   │   ├── generator.py         # LLM-assisted identity summary generation
│   │   └── injector.py          # Injects identity as immutable system context
│   ├── orchestrator.py          # Query Orchestrator (main entry point)
│   └── llm/
│       ├── provider.py          # LLM provider abstraction (OpenAI/Anthropic/Mistral)
│       └── prompt_builder.py    # Prompt assembly with retrieved context + identity
├── api/                         # FastAPI backend
│   ├── main.py                  # App entrypoint
│   ├── routers/
│   │   ├── documents.py         # POST /documents/upload
│   │   ├── identity.py          # GET/PUT /identity
│   │   ├── market.py            # POST /market/fetch
│   │   └── analyze.py           # POST /analyze (SSE streaming)
│   └── models.py                # Pydantic request/response models
├── dashboard/                   # React frontend
│   ├── src/
│   │   ├── components/
│   │   │   ├── BlendSlider.tsx
│   │   │   ├── DocumentUpload.tsx
│   │   │   ├── IdentityCard.tsx
│   │   │   ├── QuestionInput.tsx
│   │   │   └── ReportDisplay.tsx
│   │   └── pages/
│   │       └── index.tsx
│   └── package.json
├── sdk/                         # Python SDK
│   ├── analyzer.py              # MarketAnalyzer class (public API)
│   └── __init__.py
└── config/
    ├── settings.py              # Pydantic Settings (API keys, model choice, paths)
    └── defaults.py              # Default chunking params, fetch intervals
```

### Structure Rationale

- **core/:** Decoupled from web framework. Both the FastAPI backend and the Python SDK import from here. This is the only code path that matters for correctness.
- **core/fetchers/:** Each fetcher is a separate file with a shared base class. Adding a new data source means adding one file and registering it — no changes to orchestration logic.
- **core/retrieval/score_fusion.py:** Blend ratio is enforced at retrieval time (see Patterns section), not at prompt time. Centralising the logic here keeps it testable in isolation.
- **api/ vs dashboard/:** Separate directories for separate deployment concerns. Dashboard is a static SPA; FastAPI runs as a local server process.
- **sdk/:** Intentionally thin. MarketAnalyzer wraps core/orchestrator.py. No business logic lives here.

## Architectural Patterns

### Pattern 1: Retrieval-Time Alpha Weighting (Blend Ratio Implementation)

**What:** The blend ratio (alpha) is applied at retrieval time as a weighted score fusion over two separate vector collections — one for internal documents, one for market data. Each collection returns top-K chunks independently. Scores are normalized to [0, 1]. The fusion score is:

```
score = alpha * market_score + (1 - alpha) * internal_score
```

Chunks are then re-ranked by this fused score and the top-N are passed to the LLM.

**When to use:** Always. This is the primary mechanism. Retrieval-time weighting gives the user tangible, auditable control — you can show which chunks were included and why.

**Trade-offs:**
- Cleaner than prompt weighting: the LLM cannot "override" the blend by ignoring low-weight sources
- Requires normalized scores; raw cosine similarity and BM25 scores are not comparable without normalization
- Alpha = 0 means pure internal, alpha = 1 means pure market — both extremes are valid and must be tested

**Example:**

```python
def fuse_results(
    internal_chunks: list[ScoredChunk],
    market_chunks: list[ScoredChunk],
    alpha: float,
) -> list[ScoredChunk]:
    """Alpha-weighted score fusion. alpha=1.0 → pure market, alpha=0.0 → pure internal."""
    def normalize(chunks):
        if not chunks:
            return []
        max_score = max(c.score for c in chunks) or 1.0
        return [ScoredChunk(c.text, c.source, c.score / max_score) for c in chunks]

    internal_norm = {c.text: c for c in normalize(internal_chunks)}
    market_norm   = {c.text: c for c in normalize(market_chunks)}

    all_texts = set(internal_norm) | set(market_norm)
    fused = []
    for text in all_texts:
        i_score = internal_norm.get(text, ScoredChunk(text, "", 0.0)).score
        m_score = market_norm.get(text, ScoredChunk(text, "", 0.0)).score
        fused.append(ScoredChunk(text, ..., alpha * m_score + (1 - alpha) * i_score))

    return sorted(fused, key=lambda c: c.score, reverse=True)
```

### Pattern 2: Company Identity Pin as Immutable System Context

**What:** The company identity summary is generated once from uploaded documents (LLM-assisted), reviewed/edited by the user, then stored locally. On every analysis request, it is injected into the LLM system prompt as a non-negotiable prefix — before any retrieved chunks. It is never subject to the blend ratio.

**When to use:** Every query. The identity pin is unconditional.

**Trade-offs:**
- Consumes a fixed portion of the context window on every call (~500–800 tokens for a dense company summary)
- Eliminates the failure mode where high alpha causes the LLM to recommend strategies irrelevant to the company's actual capabilities
- Must be kept concise — a bloated identity pin competes with retrieved chunks for context window space

**Example prompt structure:**

```
[SYSTEM]
You are a strategic market analyst. The company you are advising is described below.
This description is fixed — it must inform every conclusion you draw.

--- COMPANY IDENTITY ---
{identity_pin}
--- END IDENTITY ---

[USER CONTEXT - from retrieval]
Internal documents (weight: {1-alpha:.0%}):
{internal_chunks}

Market signals (weight: {alpha:.0%}):
{market_chunks}

[USER QUESTION]
{question}
```

### Pattern 3: Dual-Collection Vector Store (Namespace Separation)

**What:** Internal documents and market data are stored in separate ChromaDB collections (or namespaces). Each collection maintains its own embedding index. Queries run against both independently before fusion.

**When to use:** This separation is required to make the blend ratio meaningful. If internal and market data are mixed in a single collection, you cannot selectively weight each source at retrieval time.

**Trade-offs:**
- Slightly more storage overhead vs. a single collection with metadata filters
- Simplifies score attribution — you always know which collection a chunk came from
- Enables independent re-indexing (e.g., market data refreshed hourly; internal docs re-indexed on upload)

### Pattern 4: Fetcher-Per-Source with Async Scheduling

**What:** Each external data source (news, SEC, Reddit, Google Trends, stocks) is an independent async fetcher class implementing a shared interface. Fetchers run on a schedule (e.g., every 6 hours) or on-demand when the user clicks "Refresh market data." Fetched raw text is processed through the same ingestion pipeline as internal documents.

**When to use:** Always for external sources. The abstraction makes adding/removing sources trivial and allows per-source error handling (e.g., Reddit rate limits) without blocking other sources.

**Trade-offs:**
- Each fetcher must handle its own pagination, rate limiting, and API key management
- Some sources (Google Trends, Reddit) require no API key; others (NewsAPI, Finnhub) do — the config layer must make this clear to the user

## Data Flow

### Flow 1: Document Upload → Internal Vector Store

```
User uploads file (PDF/XLSX/DOCX/HTML)
    ↓
Document Ingestion Pipeline
    ├── Loader (Unstructured.io) → raw text + metadata
    ├── Chunker (by_title or fixed-size, 400-600 tokens, 50-token overlap)
    ├── Embedder (sentence-transformers/all-MiniLM-L6-v2 or user-configured)
    └── ChromaDB internal_docs collection ← store chunks + embeddings
                ↓
        (async, same pipeline)
Identity Generator reads all internal_docs chunks
    ↓
LLM summarizes into structured company identity (~500 tokens)
    ↓
User reviews identity in dashboard → confirms or edits
    ↓
Identity Store (SQLite) ← persist reviewed identity
```

### Flow 2: Market Fetch → Market Vector Store

```
Trigger: user clicks "Refresh" OR scheduled interval
    ↓
Fetcher Pipeline (parallel async tasks)
    ├── news.py    → NewsAPI / Finnhub / RSS articles
    ├── sec.py     → SEC EDGAR filings (10-K, 10-Q)
    ├── reddit.py  → PRAW top posts from target subreddits
    ├── trends.py  → pytrends keyword interest-over-time
    └── stocks.py  → yfinance OHLCV + news sentiment
            ↓
Same Ingestion Pipeline (chunk + embed)
            ↓
ChromaDB market_data collection ← store chunks + embeddings
(with source metadata: type, fetched_at, url)
```

### Flow 3: User Question → Report (Critical Path)

```
User types question + sets alpha slider (e.g., 0.7)
    ↓
Query Orchestrator receives: {question, alpha}
    │
    ├── Load identity pin from Identity Store
    │
    ├── [Parallel]
    │   ├── Internal Retriever: embed question → query internal_docs → top-15 chunks
    │   └── Market Retriever:   embed question → query market_data  → top-15 chunks
    │
    ├── Score Fusion: alpha-weighted fusion → top-10 fused chunks
    │
    ├── Prompt Builder:
    │   ├── System: identity pin (immutable)
    │   ├── Context: fused chunks with source attribution
    │   └── User: original question
    │
    ├── LLM Provider (user's API key: OpenAI / Anthropic / Mistral)
    │   └── streaming response via SSE
    │
    └── Report Assembler → narrative + chart data + source citations
            ↓
    Dashboard renders report (charts via Recharts, sources listed)
```

### Flow 4: Python SDK Usage

```
User code: analyzer.analyze(question, alpha=0.7)
    ↓
sdk/analyzer.py → core/orchestrator.py (same path as Flow 3)
    ↓
Returns: AnalysisResult(narrative, charts, sources, identity_used)
```

## Suggested Build Order

Dependencies drive this order. Each phase unlocks the next.

| Phase | Component | Depends On | Rationale |
|-------|-----------|------------|-----------|
| 1 | Document Ingestion Pipeline | Nothing | Foundation for all retrieval |
| 2 | Internal Vector Store (ChromaDB) | Ingestion pipeline | Stores internal doc chunks |
| 3 | Internal RAG Retriever | Vector store | Proves retrieval works before adding market data |
| 4 | Company Identity Generator + Pin | Internal retriever | Requires docs are indexed; LLM call |
| 5 | Market Fetchers | Nothing (parallel to 1-4) | Can build independently |
| 6 | Market Vector Store | Market fetchers | Same store, separate collection |
| 7 | Score Fusion Engine | Both retrievers | Requires both retrieval paths proven |
| 8 | LLM Provider Abstraction | Identity pin + fusion | Needs context to be assembled |
| 9 | Query Orchestrator | All above | Wires everything together |
| 10 | FastAPI Backend | Orchestrator | Exposes orchestrator via HTTP |
| 11 | Web Dashboard | FastAPI backend | UI over working backend |
| 12 | Python SDK | Orchestrator (same as backend) | Thin wrapper, last to build |

**Key insight:** Phases 1-4 (internal RAG + identity) and Phase 5 (market fetchers) can be developed in parallel by splitting the work. They only merge at Phase 7 (score fusion).

## Blend Ratio: Three Approaches Compared

The blend ratio is the core UX innovation. Three implementation strategies exist:

| Approach | How It Works | Pros | Cons | Verdict |
|----------|--------------|------|------|---------|
| **Retrieval-time weighting** (recommended) | Normalize scores from each collection; apply alpha * market + (1-alpha) * internal; re-rank | Auditable, LLM-agnostic, user can see which chunks won | Requires score normalization across collections | Use this |
| **Prompt weighting** | Tell LLM "weight market data 70%, internal 30%" in system prompt | Simple to implement | LLM ignores instructions inconsistently; not auditable | Avoid |
| **Token budget allocation** | Reserve N% of context window tokens for each source | Deterministic token usage | Does not account for relevance; low-scoring chunks can crowd out high-scoring ones | Avoid |

**Recommendation:** Retrieval-time alpha-weighted score fusion is the only approach that gives the user meaningful, auditable control. Implement it in `core/retrieval/score_fusion.py` as a pure function (easy to unit test).

## Integration Points

### External Services

| Service | Integration Pattern | API Key Required | Notes |
|---------|---------------------|-----------------|-------|
| NewsAPI | REST API, httpx async client | Yes (free tier: 100 req/day) | Good for headlines; limited full-text |
| Finnhub | REST API | Yes (free tier available) | News + SEC filings sentiment |
| SEC EDGAR | REST API (no key needed) | No | Full-text filings; XBRL structured data |
| Reddit | PRAW Python library | Yes (OAuth app) | Rate limited; respect r/API rules |
| Google Trends | pytrends (scraping wrapper) | No | Fragile; may break on Google changes |
| yfinance | Unofficial Yahoo Finance scraper | No | Reliable for OHLCV; no SLA |
| OpenAI / Anthropic / Mistral | Official Python SDKs | User-provided | Provider-agnostic via abstraction layer |

### Internal Boundaries

| Boundary | Communication | Notes |
|----------|---------------|-------|
| Dashboard ↔ FastAPI | HTTP REST + SSE streaming | SSE for streaming LLM responses; REST for everything else |
| FastAPI ↔ Orchestrator | Direct Python function call | No inter-process; same Python process |
| Orchestrator ↔ Vector Stores | ChromaDB Python client | Embedded mode (no separate process); simplest local-first setup |
| Orchestrator ↔ LLM Provider | Provider SDK (async) | Wrapped behind a common interface to allow switching providers |
| SDK ↔ Orchestrator | Direct Python import | SDK is a thin public wrapper; no HTTP boundary |
| Fetchers ↔ Market Store | Direct Python | Fetchers write to ChromaDB via store abstraction |

## Anti-Patterns

### Anti-Pattern 1: Single Mixed Vector Collection

**What people do:** Store internal docs and market data in the same ChromaDB collection, using metadata filters to distinguish them.

**Why it's wrong:** You cannot apply the alpha blend ratio at retrieval time if you cannot separately query each source. You'd have to retrieve all results and filter afterward, which destroys retrieval precision and makes score fusion meaningless.

**Do this instead:** Two collections — `internal_docs` and `market_data` — queried independently, merged in the score fusion step.

### Anti-Pattern 2: Prompt-Based Blend Ratio

**What people do:** Add "weight market data at 70% and internal data at 30%" to the system prompt instead of implementing retrieval-time weighting.

**Why it's wrong:** LLMs do not reliably follow proportional weighting instructions. The user sets alpha=0.3 (30% market) and the LLM may still over-index on market data if those chunks are more relevant or more verbose. It is not auditable.

**Do this instead:** Retrieval-time alpha-weighted score fusion. The LLM only sees the post-fusion top-N chunks. The weighting is done before the LLM is involved.

### Anti-Pattern 3: Regenerating Identity Pin on Every Query

**What people do:** Re-summarize internal documents into a company identity on every analysis request.

**Why it's wrong:** Slow (LLM call per query), expensive (wastes tokens), and inconsistent (the summary varies between calls).

**Do this instead:** Generate identity once on first ingestion (or when documents change), persist it to SQLite/JSON, load it from disk on every query. Let the user trigger regeneration explicitly via the dashboard.

### Anti-Pattern 4: Chunking Entire Spreadsheets as One Document

**What people do:** Load an XLSX file as a single text blob and treat it as one chunk.

**Why it's wrong:** Spreadsheets contain dense tabular data; a single-chunk approach either exceeds the embedding model's token limit or produces a chunk so large it matches everything and nothing.

**Do this instead:** Use Unstructured.io's table-aware partitioning. Convert each table to a structured text representation (CSV-style rows), chunk by logical table section, and store with metadata indicating the sheet and row range.

### Anti-Pattern 5: Blocking the Event Loop with Fetchers

**What people do:** Call external APIs synchronously inside a FastAPI route handler.

**Why it's wrong:** Fetching news, SEC filings, and Reddit data can take 10-60 seconds. Blocking the event loop hangs the entire application.

**Do this instead:** Run all fetchers as async tasks (asyncio.gather) or as background tasks using FastAPI's BackgroundTasks. The dashboard should show a "fetching..." state and poll for completion.

## Scaling Considerations

This is a local-first tool — "scale" means handling larger document sets and more frequent fetches on a single machine, not horizontal scaling.

| Concern | At launch (small corpus) | At 1K internal docs | At 10K+ internal docs |
|---------|--------------------------|--------------------|-----------------------|
| Vector store | ChromaDB embedded (in-process) | ChromaDB embedded (fine up to ~1M vectors) | ChromaDB still fine; consider Qdrant if memory is tight |
| Embedding speed | On-demand per upload | On-demand acceptable | Consider batched background embedding |
| LLM context window | Top-10 fused chunks (~3K tokens) | Same | Add reranker (cross-encoder) to improve chunk quality before sending |
| Market fetch volume | Fetch all sources on demand | Schedule fetches; store with TTL | Add deduplication fingerprinting |
| Identity pin size | 500 tokens | 500 tokens (keep it bounded) | Enforce max token limit on identity summary generation |

### Scaling Priorities

1. **First bottleneck:** Embedding speed on large document uploads. Fix: batch embedding with configurable batch size; show progress in dashboard.
2. **Second bottleneck:** Context window crowding when many chunks are equally relevant. Fix: add a cross-encoder reranker after score fusion (e.g., `cross-encoder/ms-marco-MiniLM-L-6-v2`) to select the most relevant top-N before prompt assembly.

## Sources

- [Advanced RAG — Reciprocal Rank Fusion in Hybrid Search (Feb 2026)](https://glaforge.dev/posts/2026/02/10/advanced-rag-understanding-reciprocal-rank-fusion-in-hybrid-search/)
- [Hybrid Search Done Right: BM25 + HNSW + RRF (Feb 2026)](https://ashutoshkumars1ngh.medium.com/hybrid-search-done-right-fixing-rag-retrieval-failures-using-bm25-hnsw-reciprocal-rank-fusion-a73596652d22)
- [Optimizing RAG with Hybrid Search and Reranking — Superlinked VectorHub](https://superlinked.com/vectorhub/articles/optimizing-rag-with-hybrid-search-reranking)
- [Chroma vs Qdrant: Best Vector Database for Local Development](https://zenvanriel.com/ai-engineer-blog/chroma-vs-qdrant-local-development/)
- [Production RAG in 2026: LangChain vs LlamaIndex](https://rahulkolekar.com/production-rag-in-2026-langchain-vs-llamaindex/)
- [LlamaIndex vs LangChain: Which RAG Framework Wins in 2025?](https://sider.ai/blog/ai-tools/langchain-vs-llamaindex-which-rag-framework-wins-in-2025)
- [Unstructured.io — What Matters for LLM Data Ingestion](https://unstructured.io/blog/understanding-what-matters-for-llm-ingestion-and-preprocessing)
- [Chunking Strategies to Improve LLM RAG Pipeline Performance — Weaviate](https://weaviate.io/blog/chunking-strategies-for-rag)
- [Context Engineering for LLM Apps: Prompts, System Messages, Tools, Memory](https://aishwaryasrinivasan.substack.com/p/context-engineering-for-llm-apps)
- [Full-stack RAG: Streaming with FastAPI and React](https://medium.com/@o39joey/full-stack-rag-streaming-with-fastapi-react-part-2-33ec2f76ce8a)
- [Building a RAG System with LangChain and FastAPI — DataCamp](https://www.datacamp.com/tutorial/building-a-rag-system-with-langchain-and-fastapi)
- [From RAG to Context: 2025 Year-End Review — RAGFlow](https://ragflow.io/blog/rag-review-2025-from-rag-to-context)
- [Finnhub SEC Filings Sentiment API](https://finnhub.io/docs/api/filings-sentiment)

---
*Architecture research for: local-first RAG market intelligence tool (Market Trend Analyzer)*
*Researched: 2026-03-14*
