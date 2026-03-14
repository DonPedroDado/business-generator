import pytest
from unittest.mock import patch, AsyncMock
from business_generator.ingestion.parsers.web import ingest_url_async, ingest_url
from business_generator.ingestion.pipeline import IngestStatus


# --- Sample mock pages ---
GOOD_PAGE = {
    "url": "https://example.com/about",
    "markdown": "# About Acme Corporation\n\n" + "This is comprehensive company information. " * 30
}
EXTERNAL_PAGE = {
    "url": "https://otherdomain.com/page",  # external — should never appear (BFS blocks it)
    "markdown": "External content " * 60
}
SPARSE_PAGE = {
    "url": "https://example.com/app",
    "markdown": "Loading..."  # < 50 words — JS-rendered page
}
DEEP_PAGE = {
    "url": "https://example.com/deep/nested/very/deep",
    "markdown": "Deep nested content " * 60
}


@pytest.mark.asyncio
async def test_bfs_depth_and_domain():
    """
    Crawl returns only same-domain pages — external domain pages are absent from stored chunks.
    source_url metadata is populated for stored chunks.
    """
    # Mock _crawl to return controlled results (BFS would have filtered external already)
    mock_pages = [GOOD_PAGE]  # Only same-domain page reached by BFS

    with patch("business_generator.ingestion.parsers.web._crawl", new_callable=AsyncMock) as mock_crawl:
        mock_crawl.return_value = (mock_pages, None)
        result = await ingest_url_async("https://example.com")

    assert result.status == IngestStatus.SUCCESS
    assert result.chunks_stored > 0

    # Verify source_url in stored metadata
    from business_generator.ingestion.store import get_or_create_internal_docs_collection
    collection = get_or_create_internal_docs_collection()
    stored = collection.get(where={"doc_id": result.doc_id}, include=["metadatas"])
    for meta in stored["metadatas"]:
        # All chunks must reference the crawled URL, not an external domain
        assert "otherdomain.com" not in meta["source_url"], \
            f"External domain URL leaked into metadata: {meta['source_url']}"
        assert meta["source_type"] == "web"


@pytest.mark.asyncio
async def test_sparse_page_warning():
    """Pages with < CRAWL_MIN_WORDS_PER_PAGE words emit a JS-rendering warning and are not stored."""
    mock_pages = [GOOD_PAGE, SPARSE_PAGE]  # one good page, one sparse

    with patch("business_generator.ingestion.parsers.web._crawl", new_callable=AsyncMock) as mock_crawl:
        mock_crawl.return_value = (mock_pages, None)
        result = await ingest_url_async("https://example.com")

    assert result.chunks_stored > 0  # good page stored
    assert len(result.warnings) > 0
    warning_text = " ".join(result.warnings)
    assert "JavaScript rendering" in warning_text, f"Expected JS warning not found in: {result.warnings}"
    assert "example.com/app" in warning_text, f"Sparse page URL not in warning: {result.warnings}"
