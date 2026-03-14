# Phase 1: Document Ingestion - Context

**Gathered:** 2026-03-14
**Status:** Ready for planning

<domain>
## Phase Boundary

Build the ingestion pipeline that accepts PDF, XLSX/CSV, DOCX, and website URLs, indexes their content into ChromaDB's `internal_docs` collection with validated chunking quality, and provides document management (list, remove). User receives clear success or failure feedback — no silent ingestion. The web dashboard (Phase 7) and company identity generation (Phase 2) both depend on this layer being correct.

</domain>

<decisions>
## Implementation Decisions

### Chunking Strategy
- Structure-aware chunking — split at natural boundaries (paragraphs, headings, table rows), not fixed byte/token positions
- Target chunk size: 512 tokens
- Overlap: 10% (~50 tokens) between consecutive chunks to prevent hard boundary cuts
- XLSX/CSV: row-by-row chunking — each row (or small group of rows) becomes its own chunk with the header row prepended to every chunk for column context

### Quality Gates
- On partial parse failure: ingest what succeeded, emit a warning for each failed page/section — no silent failures, no all-or-nothing rejection
- A chunk is discarded if it is under ~20 tokens OR has >30% non-ASCII character ratio (garbled OCR/encoding indicator)
- Scanned image PDFs (where text extraction yields nothing): fail clearly with a human-readable explanation ("This PDF appears to be a scanned image and requires OCR, which is not supported in v1") — no fallback attempt, no partial garbage ingestion
- Minimum success threshold: Claude's discretion — planner should consider document size context (a 1-page document with 0 valid chunks differs from a 100-page document with 5 valid chunks)

### URL Crawler Scope
- Depth limit: 2 (submitted URL + one level of links from that page)
- Domain restriction: same domain only — never follow links to external domains
- Page cap: 50 pages per crawl job
- JavaScript-heavy pages (SPAs): static HTTP fetch only in v1. If page returns sparse content (< usable threshold), flag it clearly: "Page appears to require JavaScript rendering, which is not supported." No Playwright fallback in v1.

### Duplicate Handling
- Detection: SHA-256 content hash — content-based, not filename-based
- On duplicate: replace silently — remove old chunks from ChromaDB, ingest new version
- Near-duplicates (different hash, similar content): treated as separate documents — no fuzzy comparison in v1

### Claude's Discretion
- Minimum ingestion success threshold (planner should make this context-sensitive based on document length)
- Exact non-ASCII threshold for garbled detection (30% is a starting point — planner may tune)
- Handling of password-protected PDFs (likely: fail clearly)
- ChromaDB collection naming and metadata schema for internal_docs

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- None — greenfield project, Phase 1 is the project scaffold

### Established Patterns
- None yet — patterns established here will be inherited by all downstream phases

### Integration Points
- ChromaDB `internal_docs` collection — this is the output of Phase 1 and the input to Phase 2 (identity generation) and Phase 5 (score fusion)
- Ingestion result schema — return type from ingest functions must be defined here; Phase 2 and Phase 5 will consume it

</code_context>

<specifics>
## Specific Ideas

- No specific UI references given — Phase 1 is backend/library only; the web dashboard surface is Phase 7
- Requirements explicitly call out complex 10-K annual reports as a test case for PDF ingestion (INGEST-01 success criterion)
- INGEST-02 success criterion specifically calls out "preserves row/column structure (not flattened text)" — the row-by-row chunk strategy with header prepending is the implementation of this requirement

</specifics>

<deferred>
## Deferred Ideas

- OCR support for scanned PDFs — v2 candidate, adds Tesseract dependency
- JavaScript rendering via Playwright for SPA crawls — v2 candidate
- Near-duplicate detection across document versions — v2 candidate
- Password-protected document support — not discussed, likely v2

</deferred>

---

*Phase: 01-document-ingestion*
*Context gathered: 2026-03-14*
