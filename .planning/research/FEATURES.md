# Feature Research

**Domain:** Market intelligence / strategic business analysis tool (local-first, open-source)
**Researched:** 2026-03-14
**Confidence:** MEDIUM-HIGH (stack/feature landscape from multiple web sources; competitor UX from direct product research; specific blend-ratio UX is novel and has no direct comps)

---

## Feature Landscape

### Table Stakes (Users Expect These)

Features users assume exist. Missing these = product feels incomplete or untrustworthy.

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| Multi-format document ingestion (PDF, DOCX, XLSX, CSV) | Every BI/research tool accepts standard business formats; rejecting them breaks onboarding | MEDIUM | Use Docling or LlamaParse for layout-aware parsing; plain PyPDF2 fails on tables and scanned docs |
| Source attribution on every claim in reports | AlphaSense, Elicit, and Perplexity all do sentence-level citations; users distrust uncited AI output | MEDIUM | Cite chunk ID + source file/URL; display inline in report |
| Structured report output (narrative + charts) | Users expect analysis reports, not raw LLM text; BI tools all produce formatted deliverables | HIGH | Charts require a rendering layer (Plotly/Altair); markdown-first with chart injection |
| External market signal ingestion (news, SEC filings, Google Trends) | Market intelligence without live signals is just internal document search | HIGH | News via RSS/NewsAPI; SEC EDGAR free API; Google Trends via pytrends |
| Natural language question interface | Post-ChatGPT baseline expectation — users type questions, not SQL or filters | LOW | Straightforward with LLM; the value is in what context gets injected |
| LLM provider-agnostic configuration | Sophisticated users have existing API contracts; lock-in is a dealbreaker for open-source adoption | MEDIUM | Abstract via LiteLLM or similar; support OpenAI, Anthropic, Mistral at minimum |
| Async document processing with progress feedback | Large document sets take time; silent blocking UI kills trust | MEDIUM | Queue-based processing; poll or SSE for status updates in the web UI |
| Company identity summary: auto-generated and user-editable | Users expect to review AI-generated context about themselves before it's pinned | MEDIUM | Generate from ingested docs; show editable text area before first analysis |
| Persistent analysis history | Users return to previous analyses; no history = users lose work | MEDIUM | Store question + report + sources in local SQLite or JSON; searchable |
| Export reports (PDF, Markdown) | Business users share reports with stakeholders who don't use the tool | LOW | Markdown is free with any renderer; PDF via Weasyprint or browser print |

### Differentiators (Competitive Advantage)

Features that set this product apart. These should directly express the core value proposition.

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| Blend ratio slider (market % vs. internal %) | No competitor makes context weighting explicit and user-controlled; most tools silently decide what to prioritize | MEDIUM | The slider is a UX metaphor for RAG retrieval weighting — N chunks from external, (1-N)*total from internal; implement as a configurable retrieval ratio at query time |
| Company identity pin (always in context) | Prevents the generic AI failure mode — analysis that ignores who the company actually is | MEDIUM | Auto-summarized from ingested docs; stored separately; injected as a preamble into every LLM call regardless of blend ratio setting |
| Explicit source-type labeling in reports | Users can see "this claim comes from your Q3 report" vs. "this comes from Reuters"; builds trust in blended output | LOW | Tag every retrieved chunk at retrieval time with source type (internal/external); propagate to citation rendering |
| Local-first privacy guarantee | Competitive intelligence is sensitive; cloud tools are a hard no for many companies | LOW (architecture decision, not feature complexity) | No outbound traffic except to user's chosen LLM provider and external data APIs they configure |
| Python SDK for programmatic access | Developers can build automated pipelines — weekly market briefings, Slack summaries, CI-triggered analysis | MEDIUM | Clean class-based API; `Analyzer(config).ask("question")` returning structured result object |
| Pluggable external data source connectors | Users have different signal needs; Reddit sentiment vs. SEC filings vs. Bloomberg RSS are different audiences | HIGH | Connector interface with enable/disable per-source; community can contribute new connectors |
| Configurable blend weights per source type | Power users want "80% news, 20% SEC filings, 30% internal" not a single external/internal dial | HIGH | Defer to v1.x; introduces UX complexity; v1 slider is sufficient to validate concept |
| Snapshot and compare analyses over time | Track how market position changes quarter over quarter | HIGH | Requires versioned report storage and diff rendering; defer to v2 |

### Anti-Features (Commonly Requested, Often Problematic)

Features that seem obviously good but create disproportionate cost or undermine the product's philosophy.

| Feature | Why Requested | Why Problematic | Alternative |
|---------|---------------|-----------------|-------------|
| Cloud sync / hosted storage | Users want access from multiple machines | Violates local-first privacy guarantee; introduces infrastructure and compliance burden; conflicts with Apache 2.0 open-source model | Document explicitly that export/import of the local `.planning/` folder achieves the same goal; add export-all command |
| Built-in LLM hosting (Ollama integration) | Users want zero-config local LLM without API keys | Massively expands scope; model management, hardware requirements, performance variability are all separate products | Support Ollama's OpenAI-compatible endpoint as a valid `base_url` in config — the LiteLLM abstraction handles this for free |
| Real-time streaming analysis | Feels faster and more impressive | Streaming mid-report breaks chart rendering, source attribution assembly, and report structure; produces fragmented output | Render the full report after completion; show a progress indicator instead |
| Auto-scheduled recurring analysis | "Set it and forget it" market briefings | Requires a persistent scheduler process; conflicts with local-first model where tool is not always running | Python SDK enables this: users implement their own cron/schedule against the SDK |
| Social media monitoring (Twitter/X, LinkedIn) | Rich sentiment signal | API costs and access restrictions are prohibitive and unpredictable; X API is $100+/month for basic access | Use Reddit (free API) for public sentiment; explicitly document the exclusion and rationale |
| Built-in premium data subscriptions (Bloomberg, FactSet) | Professional-grade data | Fundamentally incompatible with open-source model; creates payment infrastructure, licensing overhead | Document connector interface so users who have existing API subscriptions can wire them in |
| Interactive report editing (in-line AI rewrite) | Users want to refine reports post-generation | Turns a research tool into a document editor — different product, different UX paradigm | Let users copy the generated Markdown and edit in their preferred editor; focus on better initial report quality |
| User accounts and multi-user workspaces | Teams want shared access | Requires auth system, RBAC, data isolation — a v3+ feature at minimum; v1 is single-user local tool | Shared analysis: export report files; shared documents: put the docs folder in a shared network drive |

---

## Feature Dependencies

```
[Document Ingestion]
    └──requires──> [Chunking + Vector Embedding]
                       └──requires──> [Vector Store (local)]
                                          └──enables──> [RAG Retrieval at Query Time]

[External Data Connectors]
    └──feeds──> [External Chunk Store]
                    └──enables──> [RAG Retrieval at Query Time]

[RAG Retrieval at Query Time]
    └──requires──> [Blend Ratio Logic]
                       └──requires──> [Company Identity Pin]
                                          └──requires──> [Company Identity Auto-Generation]
                                                             └──requires──> [Document Ingestion]

[RAG Retrieval at Query Time]
    └──produces──> [LLM Call with Assembled Context]
                       └──produces──> [Structured Report + Citations]
                                          └──enables──> [Report Rendering (charts + narrative)]

[Python SDK]
    └──wraps──> [RAG Retrieval at Query Time]
    └──wraps──> [Document Ingestion]
    └──wraps──> [External Data Connectors]

[Web Dashboard]
    └──wraps──> [Python SDK] OR calls same core logic directly
    └──requires──> [Async Processing Queue]
    └──requires──> [Persistent Analysis History]

[Persistent Analysis History]
    └──requires──> [Structured Report + Citations]

[Export (PDF/Markdown)]
    └──requires──> [Structured Report + Citations]
```

### Dependency Notes

- **Document Ingestion requires Chunking + Vector Embedding:** Raw documents must be segmented and embedded before any retrieval is possible. This is Phase 1 infrastructure — nothing works without it.
- **Company Identity Auto-Generation requires Document Ingestion:** The identity pin is derived from ingested internal docs. Cannot show/pin the summary until at least one document is processed.
- **Blend Ratio Logic requires both internal and external chunk stores:** The slider is meaningless if only one source is available. External connectors and internal ingestion must both exist before the blend UI makes sense.
- **Python SDK wraps core logic:** The SDK is a thin programmatic wrapper over the same pipeline the web dashboard uses. Build core pipeline first; SDK is a public interface layer on top.
- **Web Dashboard can wrap Python SDK OR call core directly:** Dependency direction matters for architecture. Recommend: core pipeline as library, SDK and web dashboard both consume it. Avoids circular deps.
- **Report Rendering enhances but does not block Analysis:** Text-only reports are valid v1 output; charts are a progressive enhancement. Don't block launch on chart rendering completeness.

---

## MVP Definition

### Launch With (v1)

Minimum viable product — what's needed to validate the blend ratio + company identity pin concept.

- [ ] **Document ingestion (PDF, DOCX, XLSX, CSV, plain text)** — the product has no internal context without this
- [ ] **Company identity auto-generation from ingested docs** — the core "safety mechanism" of the product; must exist before analysis
- [ ] **User review and edit of company identity summary** — trust requires human approval before pinning
- [ ] **At least 3 external connectors: news RSS, Google Trends, Reddit** — enough signal variety to demonstrate blending value; free APIs
- [ ] **Natural language question input** — the primary interaction model
- [ ] **Blend ratio slider (single external/internal axis)** — the key UX innovation; v1 does not need per-source granularity
- [ ] **Report output: narrative with source attribution** — text-only is acceptable for v1; citations are non-negotiable
- [ ] **Basic chart rendering (line charts for trends, bar charts for comparisons)** — charts are listed in PROJECT.md requirements; exclude exotic viz
- [ ] **Export to Markdown** — lowest-friction export; PDF can be v1.x
- [ ] **Web dashboard: upload, slider, question, report view** — primary interface per PROJECT.md
- [ ] **Python SDK: `Analyzer` class with `ingest()`, `ask()`, `set_blend()` methods** — developer adoption path; keep API surface minimal for v1
- [ ] **LLM provider config: OpenAI, Anthropic, Mistral** — provider-agnostic is a stated constraint
- [ ] **Persistent local analysis history (SQLite)** — users need to return to past analyses; without this the tool feels disposable

### Add After Validation (v1.x)

Add once core concept is validated with real users.

- [ ] **SEC EDGAR connector** — high-value for corporate strategy users; more complex parsing than RSS
- [ ] **Stock price / financial data connector** — useful signal for market analysis; adds a data dependency
- [ ] **Export to PDF** — users request this once they start sharing reports
- [ ] **Per-source blend weight configuration** — power user feature; only worth building if users hit the limits of the single slider
- [ ] **Analysis history search** — only matters once users have accumulated enough history that browsing fails

### Future Consideration (v2+)

Defer until product-market fit is established.

- [ ] **REST API** — explicitly deferred in PROJECT.md; implement after SDK adoption proves demand
- [ ] **CLI interface** — explicitly deferred in PROJECT.md
- [ ] **Snapshot/compare analyses over time** — requires versioned report storage and diff rendering
- [ ] **Additional connector plugin system (community contributions)** — needs a stable connector interface to design a plugin API against; too early for v1
- [ ] **Agentic deep research mode** — multi-step autonomous research (AlphaSense Deep Research pattern); complex orchestration, high hallucination risk, needs strong citation infrastructure first

---

## Feature Prioritization Matrix

| Feature | User Value | Implementation Cost | Priority |
|---------|------------|---------------------|----------|
| Document ingestion (PDF/DOCX/XLSX) | HIGH | MEDIUM | P1 |
| Company identity auto-generation | HIGH | MEDIUM | P1 |
| External connectors (RSS/Reddit/Trends) | HIGH | MEDIUM | P1 |
| Blend ratio slider | HIGH | MEDIUM | P1 |
| Company identity pin (always-in-context) | HIGH | LOW | P1 |
| Natural language question interface | HIGH | LOW | P1 |
| Source attribution in reports | HIGH | MEDIUM | P1 |
| Report rendering (narrative + basic charts) | HIGH | HIGH | P1 |
| Web dashboard | HIGH | HIGH | P1 |
| Python SDK (ingest/ask/set_blend) | HIGH | MEDIUM | P1 |
| LLM provider config (OpenAI/Anthropic/Mistral) | HIGH | LOW | P1 |
| Persistent analysis history (SQLite) | MEDIUM | MEDIUM | P1 |
| Export to Markdown | MEDIUM | LOW | P1 |
| Async processing with progress feedback | MEDIUM | MEDIUM | P2 |
| Export to PDF | MEDIUM | LOW | P2 |
| SEC EDGAR connector | MEDIUM | HIGH | P2 |
| Stock price connector | MEDIUM | MEDIUM | P2 |
| Per-source blend weights | LOW | HIGH | P3 |
| Analysis history search | LOW | MEDIUM | P3 |
| Snapshot / compare over time | MEDIUM | HIGH | P3 |
| Agentic deep research mode | HIGH | VERY HIGH | P3 |

**Priority key:**
- P1: Must have for launch
- P2: Should have, add when possible
- P3: Nice to have, future consideration

---

## Competitor Feature Analysis

| Feature | AlphaSense | Crayon/Klue | Perplexity Deep Research | Our Approach |
|---------|------------|-------------|--------------------------|--------------|
| Internal document ingestion | Yes (enterprise upload) | No (external signals only) | No | Yes — core feature; differentiates from external-only tools |
| External market signals | Yes (500M+ docs, premium) | Yes (web crawl + news) | Yes (live web search) | Yes — free/open APIs; no premium data lock-in |
| Blend internal + external | Partially (search scope) | No | No | Yes — explicit slider; no competitor makes this user-controlled |
| Company identity anchor | No | No | No | Yes — unique to this product |
| Source attribution | Yes (sentence-level) | Partial | Yes (citations) | Yes — required for trust; sentence-level where possible |
| Report charts/visuals | Yes | Battlecards (structured) | Partial | Yes — Plotly/Altair charts embedded in narrative |
| LLM provider choice | No (proprietary) | No (proprietary) | No (proprietary) | Yes — user brings their own key; no vendor lock-in |
| Local/private execution | No (cloud) | No (cloud) | No (cloud) | Yes — local-first; data stays on machine |
| Python SDK | Yes (AlphaSense API, paid) | No | No | Yes — open-source; developer adoption path |
| Price | $25k+/year | $15k-40k/year | $20/month (Pro) | Free and open-source |

---

## Document Ingestion UX — Specific Notes

The ingestion UX is the first impression. Based on research:

1. **Drag-and-drop multi-file upload** is the expected baseline. A file picker is not enough.
2. **Show per-file processing status** (queued → parsing → embedding → done). Users abandon tools that show a spinner for 2+ minutes with no feedback.
3. **Warn on unsupported formats** rather than silently failing. Common culprits: password-protected PDFs, corrupted XLSX, images-only PDFs without text layer.
4. **Display ingested document list** with document name, page count, ingestion date, and a remove button. Users need to know what context the tool has.
5. **Re-ingestion on update** — if a user uploads a new version of a doc, old chunks should be replaced, not duplicated.
6. **Semantic chunking** preferred over fixed-size chunking; preserves table and section context. Use Docling for layout-aware parsing.

## Python SDK — API Design Notes

Based on Python SDK ergonomics research, the SDK should follow these patterns:

```python
# Target API shape for v1
from market_analyzer import Analyzer

# Initialization — config file or explicit args
analyzer = Analyzer(config="~/.market_analyzer/config.yaml")
# or
analyzer = Analyzer(llm_provider="anthropic", llm_api_key="sk-...")

# Document ingestion
analyzer.ingest("./docs/annual_report_2024.pdf")
analyzer.ingest("./docs/strategy/")  # Directory support

# Review and confirm identity
summary = analyzer.get_company_identity()
print(summary.text)
analyzer.set_company_identity(edited_text)  # Optional override

# Configure blend ratio (0.0 = all internal, 1.0 = all external)
analyzer.set_blend(0.7)  # 70% external signals, 30% internal docs

# Ask a strategic question
result = analyzer.ask("Should we expand into Southeast Asia?")

# Access structured result
print(result.narrative)      # str — full analysis text
print(result.sources)        # list[Source] — citations with type labels
print(result.charts)         # list[Chart] — chart specs (Plotly/Vega-Lite)
result.export("report.md")   # Markdown export
```

Key design principles:
- **No mandatory chaining** — each method call is independent and returns a meaningful value
- **Config file as first-class** — avoid requiring API keys as positional args (security risk in shell history)
- **Structured result object** — not raw strings; enables downstream programmatic use
- **Synchronous by default** — async variant (`await analyzer.ask_async(...)`) for pipeline use
- **Typed** — full type hints; mypy-compatible; enables IDE autocomplete

---

## Sources

- [Top Market Intelligence Tools in 2026 — AlphaSense](https://www.alpha-sense.com/resources/product-articles/market-intelligence-tools/)
- [15 best market intelligence software tools for 2026 — Guideflow](https://www.guideflow.com/blog/market-intelligence-software)
- [Best Competitive and Market Intelligence Tools Reviews 2026 — Gartner Peer Insights](https://www.gartner.com/reviews/market/competitive-and-market-intelligence-tools)
- [Kompyte vs. Crayon and Klue — Kompyte](https://www.kompyte.com/kompyte-klue-crayon-comparison)
- [AlphaSense vs Perplexity — AlphaSense](https://www.alpha-sense.com/compare/alphasense-vs-perplexity/)
- [AlphaSense Launches Deep Research — AlphaSense Press](https://www.alpha-sense.com/press/alphasense-launches-deep-research-automating-in-depth-analysis-with-agentic-ai-on-high-value-content/)
- [Hybrid RAG with Tavily: Combining Static Knowledge and Dynamic Web Data](https://blog.tavily.com/hybrid-rag-with-tavily-combining-static-knowledge-and-dynamic-web-data/)
- [Document Ingestion Guide (December 2025) — Extend.ai](https://www.extend.ai/resources/document-ingestion-ai-processing-guide)
- [Chunking Strategies to Improve LLM RAG Pipeline Performance — Weaviate](https://weaviate.io/blog/chunking-strategies-for-rag)
- [Elicit: AI for scientific research (source citation model)](https://elicit.com/)
- [6 Best RAG Tools for Your Enterprise in 2026 — cake.ai](https://www.cake.ai/blog/best-open-source-rag-tools)
- [10 Best RAG Tools and Platforms — Meilisearch](https://www.meilisearch.com/blog/rag-tools)

---
*Feature research for: Market Trend Analyzer — market intelligence / strategic analysis tool*
*Researched: 2026-03-14*
