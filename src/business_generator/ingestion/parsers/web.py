from __future__ import annotations

import asyncio
from business_generator.ingestion.pipeline import IngestResult, IngestStatus
from business_generator.ingestion.chunker import is_valid_chunk, token_count
from business_generator.ingestion.store import (
    get_or_create_internal_docs_collection, store_chunks, build_metadata
)
from business_generator.ingestion.duplicate import compute_doc_id, replace_if_exists, now_iso
from business_generator.config import (
    CHUNK_TARGET_TOKENS, CHUNK_OVERLAP_TOKENS, CRAWL_MAX_DEPTH,
    CRAWL_MAX_PAGES, CRAWL_MIN_WORDS_PER_PAGE
)


def _split_markdown_into_chunks(
    markdown: str,
    target_tokens: int = CHUNK_TARGET_TOKENS,
    overlap_tokens: int = CHUNK_OVERLAP_TOKENS,
) -> list[str]:
    """
    Split markdown text at paragraph boundaries into ~target_tokens chunks with overlap.
    Uses double-newline as paragraph separator (natural markdown boundary).
    """
    paragraphs = [p.strip() for p in markdown.split("\n\n") if p.strip()]
    if not paragraphs:
        return []

    chunks: list[str] = []
    current_parts: list[str] = []
    current_tokens = 0
    overlap_tail = ""

    for para in paragraphs:
        para_tokens = token_count(para)
        if current_tokens + para_tokens > target_tokens and current_parts:
            chunk_text = overlap_tail + "\n\n".join(current_parts)
            chunks.append(chunk_text)
            # Build overlap tail
            combined = "\n\n".join(current_parts)
            words = combined.split()
            overlap_word_count = max(1, overlap_tokens * 3 // 4)
            overlap_tail = " ".join(words[-overlap_word_count:]) + "\n\n" if words else ""
            current_parts = [para]
            current_tokens = para_tokens
        else:
            current_parts.append(para)
            current_tokens += para_tokens

    if current_parts:
        chunks.append(overlap_tail + "\n\n".join(current_parts))

    return chunks


async def _crawl(start_url: str) -> tuple[list[dict], str | None]:
    """
    Run BFS crawl. Returns (page_results, error_message_or_None).
    Each page result: {"url": str, "markdown": str}.
    """
    try:
        from crawl4ai import AsyncWebCrawler, CrawlerRunConfig
        from crawl4ai.deep_crawling import BFSDeepCrawlStrategy
    except ImportError as e:
        return [], f"crawl4ai not installed: {e}"

    try:
        strategy = BFSDeepCrawlStrategy(
            max_depth=CRAWL_MAX_DEPTH,
            include_external=False,
            max_pages=CRAWL_MAX_PAGES,
        )
        config = CrawlerRunConfig(deep_crawl_strategy=strategy)
        async with AsyncWebCrawler() as crawler:
            results = await crawler.arun(url=start_url, config=config)

        pages = []
        for r in results:
            if hasattr(r, "success") and not r.success:
                continue
            markdown = getattr(r, "markdown", "") or ""
            url = getattr(r, "url", start_url)
            pages.append({"url": url, "markdown": markdown})
        return pages, None

    except Exception as e:
        error_msg = str(e)
        if "Executable doesn't exist" in error_msg or "playwright" in error_msg.lower():
            return [], (
                "Playwright browser not found. Run: playwright install chromium\n"
                f"Original error: {error_msg}"
            )
        return [], f"Crawl failed: {error_msg}"


async def ingest_url_async(start_url: str) -> IngestResult:
    """
    Async entry point — crawl start_url and index content into internal_docs.
    doc_id is SHA-256 of the URL (not content) — re-crawling same URL replaces old content.
    """
    filename = start_url  # URLs used as filename for display purposes
    doc_id = compute_doc_id(start_url.encode())
    collection = get_or_create_internal_docs_collection()
    ingested_at = now_iso()

    pages, crawl_error = await _crawl(start_url)

    if crawl_error and not pages:
        return IngestResult(
            status=IngestStatus.FAILURE,
            doc_id=doc_id, filename=filename,
            chunks_stored=0, chunks_discarded=0,
            error=crawl_error,
        )

    all_chunks: list[str] = []
    all_metas: list[dict] = []
    all_warnings: list[str] = []
    discarded = 0

    for page in pages:
        url = page["url"]
        markdown = page["markdown"]
        word_count = len(markdown.split())

        # Sparse content detection — JS-rendered page (locked decision + research pitfall 5)
        if word_count < CRAWL_MIN_WORDS_PER_PAGE:
            all_warnings.append(
                f"Page at {url} appears to require JavaScript rendering, "
                f"which is not supported. Content too sparse ({word_count} words) — skipped."
            )
            discarded += 1
            continue

        page_chunks = _split_markdown_into_chunks(markdown)

        for chunk in page_chunks:
            if not is_valid_chunk(chunk):
                discarded += 1
                continue
            all_chunks.append(chunk)
            all_metas.append(build_metadata(
                doc_id=doc_id,
                filename=filename,
                source_type="web",
                chunk_index=len(all_chunks) - 1,
                total_chunks=0,   # patched after loop
                ingested_at=ingested_at,
                source_url=url,   # page-level URL for attribution
            ))

    total = len(all_chunks)
    if total == 0:
        return IngestResult(
            status=IngestStatus.FAILURE,
            doc_id=doc_id, filename=filename,
            chunks_stored=0, chunks_discarded=discarded,
            warnings=all_warnings,
            error=f"No valid content could be extracted from '{start_url}'.",
        )

    # Patch total_chunks
    for m in all_metas:
        m["total_chunks"] = total

    replace_if_exists(collection, doc_id)
    store_chunks(collection, doc_id, all_chunks, all_metas)

    status = IngestStatus.SUCCESS if not all_warnings else IngestStatus.PARTIAL
    return IngestResult(
        status=status,
        doc_id=doc_id, filename=filename,
        chunks_stored=total, chunks_discarded=discarded,
        warnings=all_warnings,
    )


def ingest_url(start_url: str) -> IngestResult:
    """Synchronous wrapper for ingest_url_async — for use in non-async contexts."""
    return asyncio.run(ingest_url_async(start_url))
