# Market Trend Analyzer

## What This Is

Market Trend Analyzer is an open-source tool that answers strategic business questions — "Should we expand into Southeast Asia?" — by blending external market signals with a company's own internal documents. Users control the blend ratio (e.g., 70% market / 30% internal) to produce analysis that is grounded in both what the market is doing and what their company actually does.

## Core Value

Every analysis is anchored to a company identity summary auto-generated from the user's uploaded documents — so no matter how the blend ratio is set, the LLM never loses track of who the company is and never steers them toward irrelevant directions.

## Requirements

### Validated

(None yet — ship to validate)

### Active

- [ ] User can set a blend ratio (market signals vs. internal documents) via a slider
- [ ] Tool ingests internal documents (PDFs, spreadsheets, annual reports, strategy docs, website content)
- [ ] Tool auto-generates a company identity summary from uploaded documents, shown for user review
- [ ] Company identity summary is pinned to every analysis regardless of blend ratio
- [ ] Tool fetches external market signals (news, stock data, Reddit sentiment, SEC filings, Google Trends, RSS feeds)
- [ ] User can type a strategic question and receive a chart-rich report with source attribution
- [ ] Report output includes charts and visuals alongside narrative analysis
- [ ] Web dashboard is the primary interface (slider, document upload, question input, report display)
- [ ] Python SDK for developers building on top of the tool
- [ ] Tool runs entirely locally — user provides their own LLM API key (OpenAI, Anthropic, Mistral, etc.)

### Out of Scope

- REST API — deferred to v2
- CLI interface — deferred to v2
- Cloud-hosted / managed service — Apache 2.0 open-source only, no SaaS offering
- Built-in LLM hosting — user always brings their own API key

## Context

- Pure open-source project, Apache 2.0 license
- Local-first architecture — no data leaves the user's machine except to their chosen LLM provider
- The blend ratio is the key UX innovation: it makes the market vs. internal weighting explicit and controllable, preventing the common failure mode where generic AI analysis ignores the company's actual business
- The company identity pin is the core safety mechanism: auto-generated from internal docs, reviewed by user, always included in LLM context
- v1 focuses on two interfaces: web dashboard (primary) and Python SDK (developer adoption)

## Constraints

- **License**: Apache 2.0 — all components must be compatible
- **Architecture**: Local-first — no required backend cloud services
- **LLM**: Provider-agnostic — must support OpenAI, Anthropic, Mistral at minimum
- **Distribution**: Pure open-source — no paid tier or managed cloud to design around

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Apache 2.0 license | Maximum adoption, permissive for commercial use | — Pending |
| Web dashboard + Python SDK for v1 | Dashboard covers non-technical users; SDK covers developers building on top | — Pending |
| CLI and REST API deferred | Reduces v1 scope without blocking core value | — Pending |
| Company identity auto-generated, not manual | Reduces friction; users review before pinning | — Pending |
| Local-first with user-provided API key | Privacy, no infrastructure costs, no vendor lock-in | — Pending |

---
*Last updated: 2026-03-14 after initialization*
