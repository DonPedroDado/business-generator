# Pitfalls Research

**Domain:** Market Intelligence / RAG / Business Intelligence Tool (Local-First, Open-Source)
**Researched:** 2026-03-14
**Confidence:** MEDIUM-HIGH (sources verified across multiple credible references; some findings are WebSearch-only where marked)

---

## Critical Pitfalls

### Pitfall 1: Blend Ratio Is UX Theater Without Retrieval Weighting

**What goes wrong:**
The blend ratio slider (market vs. internal) is implemented as a UI element that changes a prompt instruction ("focus 70% on market data"), but the underlying retrieval still fetches equal context from both source pools. The LLM receives equal-weight context regardless of the slider position, making the core UX innovation cosmetic rather than functional.

**Why it happens:**
Developers build the slider first (visible progress) and assume they can tune the prompt to honor it later. In practice, prompt instructions about weighting are ignored or inconsistently applied by LLMs — the model attends to what is present in the context window, not what the prompt claims is important.

**How to avoid:**
Implement the blend ratio as a retrieval-time control, not a prompt instruction. The slider must control how many chunks are fetched from each pool: a 70/30 market/internal ratio means 70% of retrieved chunks come from the external data index and 30% from the internal document index, before any context is passed to the LLM. Validate that changing the slider produces measurably different source distribution in outputs.

**Warning signs:**
- Changing the slider has no effect on which sources appear in the report's attribution section
- User feedback that the tool "always feels the same" regardless of slider position
- Internal testing where 0% internal and 100% internal produce nearly identical outputs for the same query

**Phase to address:**
Core RAG pipeline phase — before any UI work on the slider. The retrieval weighting architecture must be designed first; the slider UI is just its frontend.

---

### Pitfall 2: Company Identity Summary Gets Overwhelmed or Ignored at High Market Ratios

**What goes wrong:**
The company identity summary is pinned to every prompt as a safety mechanism. At high market ratios (e.g., 90% market data), the total context fills with market signals and the company identity block — though present — gets buried in the middle of a long context. The LLM de-emphasizes it due to the "lost in the middle" attention degradation, defeating the core product guarantee.

**Why it happens:**
The "lost in the middle" phenomenon is well-documented: transformer models exhibit a U-shaped performance curve where information at the beginning and end of context receives the most attention, while middle content is underweighted by 30%+ in some models. Appending the company identity as a generic system prompt block does not guarantee the LLM attends to it.

**How to avoid:**
Pin the company identity to the beginning of the system prompt (primacy position) every time, and enforce a token budget for it (e.g., max 500 tokens). Consider appending a compressed one-sentence company identity reminder at the very end of the user message as well (recency position). Never let it float to the middle. Validate by running identical queries with the identity block removed and checking if outputs differ — if they do not differ, the block is being ignored.

**Warning signs:**
- Analysis outputs that would apply equally to any company in the sector
- Reports recommending strategies that contradict the company's stated capabilities from its internal documents
- LLM outputs that reference company identity facts correctly at 50/50 blend but incorrectly at 90/10 blend

**Phase to address:**
Prompt architecture phase, immediately after implementing the retrieval pipeline. Context window budgeting must be solved before feature work on report generation.

---

### Pitfall 3: PDF and Document Parsing Failures Silently Corrupt the Index

**What goes wrong:**
PDFs, spreadsheets, and annual reports contain tables, multi-column layouts, scanned images, and embedded charts. Simple text extraction produces garbled, out-of-order text that passes into the vector index without error. The embedding still succeeds, but retrieval returns semantically broken chunks — the RAG system appears to work while producing hallucinated or confused analysis grounded in corrupted context.

**Why it happens:**
Most PDF parsing libraries extract text linearly and fail on two-column layouts, reading across columns instead of down them. Tables become scrambled rows of numbers with no headers. Scanned pages return empty strings or OCR noise. Because the pipeline does not fail loudly, developers assume ingestion succeeded when it has not.

**How to avoid:**
Use a parser designed for complex document layouts (Unstructured.io or similar) rather than PyPDF2/pdfminer alone. Implement a post-parse quality check: measure average chunk length, flag chunks under 20 tokens as likely parsing failures, and flag chunks with >80% numeric content and no text headers as likely table fragments. For v1, document which file types are supported and reject others with a clear error rather than silently ingesting garbage.

**Warning signs:**
- Vector index contains chunks like "234 567 89.2 45 102" with no surrounding text
- Retrieval returns chunks that are clearly mid-sentence or cut off at column boundaries
- Company identity summary extraction produces names or figures that do not appear in the actual documents

**Phase to address:**
Document ingestion phase. Parsing quality gates must ship before any demo or user testing involving real company documents.

---

### Pitfall 4: Naive Chunking Destroys Context Needed for Business Analysis

**What goes wrong:**
Fixed-size character or token chunking (e.g., every 512 tokens) splits financial statements mid-row, separates chart titles from their data, and cuts strategy narratives at arbitrary sentence boundaries. Retrieved chunks lack the surrounding context needed to answer a question like "what is the company's revenue trend in Southeast Asia?" because no single chunk contains both the revenue figures and the regional breakdown.

**Why it happens:**
RecursiveCharacterTextSplitter is the default in LangChain and is appropriate for general prose, but business documents have structured sections (balance sheets, SWOT tables, regional breakdowns) that require structure-aware chunking. Developers use the default because it works well enough in demos on clean prose documents.

**How to avoid:**
Use semantic or structure-aware chunking for annual reports and financial documents: chunk at section boundaries (header detection), keep tables as atomic units (do not split mid-row), and use a 10-20% overlap to prevent context loss at chunk edges. Target 400-512 tokens per chunk based on February 2026 benchmark results showing recursive 512-token splitting at 69% accuracy. Add parent-document retrieval so that a matching chunk can return its surrounding section as context.

**Warning signs:**
- Retrieved chunks that contain only numbers with no labels
- Retrieval failing to surface obvious answers that exist in the source document
- Reports that correctly cite a document but misstate the figures within it

**Phase to address:**
Document ingestion phase, alongside parser selection. Chunking strategy must be validated against real sample documents before building any downstream features.

---

### Pitfall 5: External Data Source Rate Limits Block Real User Sessions

**What goes wrong:**
The tool fetches from multiple external APIs (news, Reddit, Google Trends, SEC EDGAR, RSS) at query time. During a single analysis session, a user asking three strategic questions triggers 15-30+ API calls across providers. Reddit API free tier, Google Trends alpha API, and news APIs all enforce per-minute and per-day rate limits. Users hit 429 errors mid-session and the tool fails silently or partially — reports missing entire data source categories without explaining why.

**Why it happens:**
During development, each data source is tested in isolation. The compound rate limit effect (multiple sources, multiple queries per session) is only discovered under real usage. The alpha Google Trends API (launched July 2025) has particularly opaque quota limits.

**How to avoid:**
Implement a session-level request budget tracker visible to the developer and optionally to users. Cache external API responses by query + date at the local level (SQLite or file cache) so repeat questions within a session or across sessions reuse prior fetches. For Google Trends specifically, document the alpha API quota limits and implement a fallback to the unofficial scraper approach. Rate-limit all external fetches to no more than 1 request per second per provider. Design the report generation to degrade gracefully: if one source fails, the report notes its absence rather than silently dropping that data category.

**Warning signs:**
- Reports that sometimes include Reddit sentiment and sometimes do not for the same query
- User reports of "the tool worked fine yesterday, fails today"
- Development tests passing at 1 query but failing at 5 sequential queries

**Phase to address:**
External data ingestion phase. Rate limiting and caching must be implemented before any multi-source integration testing. Do not test sources individually — always test the compound query scenario.

---

### Pitfall 6: RAG Hallucination Presented as Source-Attributed Fact

**What goes wrong:**
The LLM cites a source document or data feed in its output ("According to the Q3 2024 annual report...") but the cited content either does not support the claim or was never in the retrieved context. The source attribution gives users false confidence in fabricated analysis. In a business intelligence context where users are making strategic decisions, this is a trust-destroying failure mode.

**Why it happens:**
RAG reduces but does not eliminate hallucination. The LLM's parametric knowledge can override retrieved context, especially when retrieved content is sparse, ambiguous, or contradicts the model's training. The model may generate a plausible citation to a document it knows was ingested, even when that document does not support the specific claim.

**How to avoid:**
Implement citation grounding: for every claim in the report that carries a citation, verify programmatically that the cited chunk was in the retrieved context and that the cited text appears (or is closely paraphrased) in that chunk. Use a secondary "grounding check" LLM pass that takes the report, the retrieved chunks, and asks whether each cited claim is supported — flag ungrounded citations as "inference" rather than "cited fact." For v1, make the retrieved chunks directly visible to users in the report (collapsible source panel) so they can self-verify.

**Warning signs:**
- Source citations that reference a document section that does not exist in the uploaded files
- Numeric claims attributed to a source but differing from the actual figures in that source
- User feedback that "the report said X from document Y but I checked and Y says Z"

**Phase to address:**
Report generation phase. Grounding validation must be built into the first version of report output — retrofitting it later is technically expensive and trust damage from early users persists.

---

### Pitfall 7: Python SDK Design That Blocks Adoption

**What goes wrong:**
The SDK is designed around the web dashboard's internal architecture, requiring users to instantiate complex object graphs, understand the blend ratio internals, and manage async context managers just to run a single analysis. Developers attempting to use the SDK in a Jupyter notebook or simple script hit opaque errors before producing any output.

**Why it happens:**
SDK is often implemented as a thin wrapper over internal classes that were not designed for external use. The ergonomics of internal code (verbose constructors, required configuration objects, mandatory setup steps) are inherited by the SDK consumer.

**How to avoid:**
Design the SDK API first, separately from internal architecture. The primary SDK interface should be callable in 5 lines or fewer for the simplest case. Provide a high-level `Analyzer` class that accepts only required inputs (API key, question, optional document paths) and uses sensible defaults for everything else. Follow the pattern of tools like LiteLLM and httpx: the simple case is trivial, advanced configuration is available but not required. Ship Jupyter notebook examples as part of the SDK repository.

**Warning signs:**
- SDK "hello world" requires more than 10 lines of code
- The first parameter in the primary class is a configuration object rather than a string
- SDK module requires importing 3+ submodules to perform a basic analysis

**Phase to address:**
SDK design phase must be treated as a separate design exercise, not as a code-export phase. Design the public API contract (function signatures, return types) before implementing it, and test it against a Jupyter notebook demo before shipping.

---

### Pitfall 8: Context Clash Between Market Data and Internal Documents

**What goes wrong:**
Market signals and internal documents frequently contain contradictory information — market reports may indicate a sector is declining while the company's own strategy document asserts aggressive expansion in that sector. When both are fed to the LLM without explicit framing, the model attempts to reconcile them silently, producing outputs that misrepresent both sources or hedge so heavily they are not actionable.

**Why it happens:**
A Microsoft and Salesforce study found that contradictory or duplicate context causes up to a 39% drop in LLM reasoning performance. The model is not designed to surface contradictions — it resolves them internally, which means users never see the conflict that would be most valuable for strategic decision-making.

**How to avoid:**
Structure the prompt to present market data and internal data in explicitly labeled sections with a framing instruction: "Market signals indicate X. The company's internal documents indicate Y. Analyze the strategic tension and implications." Actively prompt the LLM to surface disagreements rather than reconcile them. This turns a failure mode into a feature — the most valuable output for a strategic question like "Should we expand into Southeast Asia?" is often the explicit tension between market signals and internal capability.

**Warning signs:**
- Reports that use vague hedging language ("while some data suggests X, other data suggests Y") without identifying which sources conflict
- Strategic recommendations that would apply equally whether the company is entering or exiting a market
- LLM outputs that clearly contradict a source document that was in the retrieved context

**Phase to address:**
Prompt engineering phase, before report template design. The contradiction-surfacing prompt pattern must be established before the report format is locked.

---

## Technical Debt Patterns

| Shortcut | Immediate Benefit | Long-term Cost | When Acceptable |
|----------|-------------------|----------------|-----------------|
| Implement blend ratio as a prompt instruction rather than retrieval control | Slider ships fast | Core UX innovation is fake; slider has no real effect | Never |
| Use PyPDF2 alone for all document parsing | Simple dependency | Silent ingestion failures on complex documents; corrupted index | Only for plain-text documents with no tables |
| Fetch all external APIs at query time with no caching | Simple implementation | Rate limits hit under real usage; slow report generation (30+ seconds) | Never in production |
| Pin company identity as a mid-prompt block | Easy implementation | Identity ignored at high market ratios due to lost-in-the-middle | Never; always pin to primacy position |
| Design SDK as a direct export of internal classes | Fast to ship | SDK ergonomics are terrible; adoption blocked | Only if SDK is explicitly labeled experimental/internal |
| Skip citation grounding validation | Report generation ships faster | Users make strategic decisions on hallucinated citations | Only for alpha/internal testing, never for public release |
| Use fixed-size chunking (512 tokens) for all document types | Simple, works on prose | Business documents (tables, financials) are mangled; retrieval breaks | Acceptable for plain prose documents only; not for annual reports or spreadsheets |

---

## Integration Gotchas

| Integration | Common Mistake | Correct Approach |
|-------------|----------------|------------------|
| Google Trends API (alpha) | Assuming stable quotas and endpoints since it launched July 2025 | Treat as alpha: implement a fallback to scraper-based approach; monitor quota usage; do not make it a required source |
| Reddit API | Using the official API's free tier for sentiment aggregation at scale | Budget for data API costs or use aggregated signals; cache all results; implement graceful degradation if Reddit is unavailable |
| SEC EDGAR | Parsing raw XBRL/XML filings directly | Use the EDGAR full-text search API (`efts.sec.gov`) for text retrieval; use python-edgar or sec-edgar-downloader for structured access |
| OpenAI / Anthropic / Mistral | Hardcoding to one provider's SDK | Use LiteLLM as the provider abstraction layer; test against all three providers before release |
| RSS feeds | Assuming consistent feed structure across sources | Implement per-feed parsers with fallback to generic feedparser; validate that entries contain usable content beyond titles |
| Local vector store (ChromaDB / FAISS) | Storing embeddings in memory only | Persist to disk; implement index rebuild detection; version the index schema alongside the application |

---

## Performance Traps

| Trap | Symptoms | Prevention | When It Breaks |
|------|----------|------------|----------------|
| Fetching all external sources synchronously | Report generation takes 45-90 seconds | Fetch all external sources concurrently (asyncio); show progress to user | First real user session |
| Re-embedding all documents on every startup | Cold start takes minutes for large document sets | Persist embeddings to disk; embed incrementally on document add/change | Document corpus exceeds ~50 documents |
| Passing full retrieved context without token budget enforcement | Context window exceeded; API error or truncation | Implement a hard token budget per source category; truncate to budget before LLM call | Any query against a large document corpus |
| Generating charts in the main Python process | Dashboard freezes during chart rendering | Generate charts in background thread or subprocess; stream report text first, inject charts after | Reports with more than 3 charts |
| Loading all company documents into memory on dashboard start | High RAM usage; slow startup | Lazy-load documents on first query; cache parsed chunks, not raw files | Document corpus exceeds 20MB |

---

## Security Mistakes

| Mistake | Risk | Prevention |
|---------|------|------------|
| Storing user's LLM API key in browser localStorage | Key exposed to XSS; key readable in browser devtools | Store in backend session or encrypted local config file; never expose in frontend state |
| Logging full prompts (which contain company documents) to disk without access control | Company confidential data in plaintext log files | Default to no prompt logging; if logging is implemented, encrypt log files and document what is captured |
| Passing uploaded documents to external services beyond the chosen LLM provider | Violates local-first privacy guarantee | Audit every library used for document processing — ensure none make outbound network calls; document the data flow clearly |
| Including sensitive internal document content in error messages | Confidential data surfaces in stack traces or error logs | Sanitize error messages; never include chunk content in error output |

---

## UX Pitfalls

| Pitfall | User Impact | Better Approach |
|---------|-------------|-----------------|
| Blend ratio slider with no feedback about what it actually changes | User assumes it works; discovers it does not when results are identical | Show live source distribution preview as user moves slider: "This analysis will draw from ~14 market sources and ~6 internal document sections" |
| Company identity summary shown once at setup, then hidden | Users do not know if it is actually influencing the analysis | Show a compact company identity badge on every report: "Analysis anchored to: [Company Name] - [1-sentence identity summary]" |
| Report generation with no progress indication | 30-60 second blank screen; users assume the tool is broken | Show streaming progress: "Fetching market signals (3/5 sources)... Retrieving internal context... Generating analysis..." |
| Error messages referencing internal concepts ("vector store timeout") | Users cannot diagnose or report the problem | Translate all internal errors to user-facing language: "We had trouble searching your documents. Try re-uploading them." |
| No explanation of why certain sources are missing from a report | Users think the data does not exist when in fact an API failed | Report must list all sources queried, with status: "Reddit sentiment: included / Google Trends: temporarily unavailable" |
| Showing raw document chunks in source attribution | Users see fragmented, garbled text from poorly parsed documents | Filter source attribution to show only chunks that meet a minimum quality threshold; show document name + section, not raw chunk text |

---

## "Looks Done But Isn't" Checklist

- [ ] **Blend ratio:** Verify that changing from 0% to 100% market ratio produces a measurably different set of source chunks in the retrieved context — not just a different prompt instruction
- [ ] **Company identity pin:** Verify that running the same query with and without the company identity block produces different outputs — if outputs are identical, the pin is being ignored
- [ ] **Document parsing:** Verify that ingesting a multi-column PDF annual report produces coherent chunks, not cross-column garbled text
- [ ] **Citation grounding:** Verify that every cited source in a generated report actually appears in the retrieved context for that query
- [ ] **Rate limiting:** Verify that running 5 sequential queries in one session does not produce 429 errors from any external data source
- [ ] **SDK ergonomics:** Verify that a developer unfamiliar with the codebase can produce a working analysis from a Jupyter notebook within 10 minutes using only the README
- [ ] **Local-first integrity:** Verify via network monitor that no document content leaves the machine to any service other than the user's chosen LLM provider
- [ ] **Error degradation:** Verify that the tool produces a partial report when one external data source fails, rather than returning an error or an incomplete report with no explanation

---

## Recovery Strategies

| Pitfall | Recovery Cost | Recovery Steps |
|---------|---------------|----------------|
| Blend ratio implemented as prompt-only | HIGH | Requires rearchitecting retrieval pipeline; vector store query logic must be rewritten; all blend ratio tests must be redone |
| Company identity ignored at high market ratios | MEDIUM | Refactor prompt template to enforce primacy position; token budget enforcement; can be done without data migration |
| Corrupted vector index from bad parsing | MEDIUM | Re-parse all documents with improved parser; re-embed; rebuild index; user must re-upload if original files not retained |
| External API rate limits blocking users | LOW-MEDIUM | Add caching layer and request throttling; can be added as a hotfix without architectural changes |
| SDK with poor ergonomics | MEDIUM | Design and ship v2 SDK API; maintain backward compat if possible; update all docs and examples |
| Hallucinated citations in reports | HIGH | Requires adding a grounding validation pass; retroactively damages user trust for previously generated reports; cannot be undone |
| Context clash producing vague outputs | MEDIUM | Update prompt templates across all analysis types; can be shipped as a prompt-only change |

---

## Pitfall-to-Phase Mapping

| Pitfall | Prevention Phase | Verification |
|---------|------------------|--------------|
| Blend ratio as UX theater | Phase: RAG pipeline / retrieval architecture | Run A/B retrieval test: verify source distribution changes with slider |
| Company identity ignored at high ratios | Phase: Prompt architecture | Run identity ablation test: compare outputs with/without identity block |
| PDF parsing failures | Phase: Document ingestion | Parse a 10-K annual report; inspect all chunks for coherence |
| Naive chunking for business documents | Phase: Document ingestion | Retrieve chunks for a financial query; verify numeric tables are intact |
| External API rate limits | Phase: External data integration | Run 5 sequential multi-source queries; verify zero 429 errors |
| RAG hallucination / false attribution | Phase: Report generation | Audit 10 reports; verify every citation appears in retrieved context |
| SDK adoption blockers | Phase: SDK design (pre-implementation) | Unboxing test: new developer, 10-minute Jupyter notebook challenge |
| Context clash / contradiction surfacing | Phase: Prompt engineering | Test contradictory scenario (bearish market + bullish internal docs); verify explicit tension is surfaced |

---

## Sources

- [RAG Hallucinations Explained: Causes, Risks, and Fixes — Mindee](https://www.mindee.com/blog/rag-hallucinations-explained)
- [Why RAG Won't Solve Generative AI's Hallucination Problem — TechCrunch](https://techcrunch.com/2024/05/04/why-rag-wont-solve-generative-ais-hallucination-problem/)
- [Lost in the Middle: How Language Models Use Long Contexts — Stanford / MIT Press (ACL)](https://direct.mit.edu/tacl/article/doi/10.1162/tacl_a_00638/119630/Lost-in-the-Middle-How-Language-Models-Use-Long)
- [Solving the "Lost in the Middle" Problem: Advanced RAG Techniques — Maxim AI](https://www.getmaxim.ai/articles/solving-the-lost-in-the-middle-problem-advanced-rag-techniques-for-long-context-llms/)
- [Context Length Alone Hurts LLM Performance Despite Perfect Retrieval — arXiv 2025](https://arxiv.org/html/2510.05381v1)
- [Best Chunking Strategies for RAG in 2025 — Firecrawl](https://www.firecrawl.dev/blog/best-chunking-strategies-rag)
- [Chunking Strategies for RAG: Best Practices — Unstructured.io](https://unstructured.io/blog/chunking-for-rag-best-practices)
- [Document Chunking for RAG: 9 Strategies Tested (2025) — LangCopilot](https://langcopilot.com/posts/2025-10-11-document-chunking-for-rag-practical-guide)
- [Best LLM-Ready Document Parsers in 2025 — Reducto](https://llms.reducto.ai/best-llm-ready-document-parsers-2025)
- [Introducing the Google Trends API (alpha) — Google Search Central, July 2025](https://developers.google.com/search/blog/2025/07/trends-api)
- [Best Google Trends Scraping APIs for 2026 — ScrapingBee](https://www.scrapingbee.com/blog/best-google-trends-api/)
- [Intercontinental Exchange Launches Reddit Signals and Sentiment Tool — BusinessWire, January 2026](https://www.businesswire.com/news/home/20260128760263/en/Intercontinental-Exchange-Launches-Reddit-Signals-and-Sentiment-Tool-Providing-Actionable-Market-Indicators-for-Investors)
- [API Rate Limiting 2026 — Levo AI](https://www.levo.ai/resources/blogs/api-rate-limiting-guide-2026)
- [Top 5 LiteLLM Alternatives in 2026 — Maxim AI](https://www.getmaxim.ai/articles/top-5-litellm-alternatives-in-2026/)
- [Context Engineering Guide in 2025 — Turing College](https://www.turingcollege.com/blog/context-engineering-guide)
- [LLM Data Privacy: Protecting Enterprise Data — Lasso Security](https://www.lasso.security/blog/llm-data-privacy)
- [A Field Guide to LLM Failure Modes — Adnan Masood, Medium](https://medium.com/@adnanmasood/a-field-guide-to-llm-failure-modes-5ffaeeb08e80)
- [Key Insights from the 2025 State of Open Source Report — OSI](https://opensource.org/blog/key-insights-from-the-2025-state-of-open-source-report)
- [Document Data Extraction in 2026: LLMs vs OCRs — Vellum AI](https://www.vellum.ai/blog/document-data-extraction-llms-vs-ocrs)

---
*Pitfalls research for: Market Intelligence / RAG / Business Intelligence Tool (Local-First, Open-Source)*
*Researched: 2026-03-14*
