import json
import uuid
import pytest
import chromadb
import fitz  # PyMuPDF — already a dep via pymupdf4llm
from unittest.mock import MagicMock
from business_generator.ingestion.store import get_or_create_internal_docs_collection


@pytest.fixture
def tmp_chroma_client():
    """In-memory ChromaDB client — isolated per test, no disk I/O.

    NOTE: chromadb EphemeralClient shares a global in-memory store across instances.
    We reset() after each test to ensure isolation.
    """
    client = chromadb.EphemeralClient()
    yield client
    try:
        client.reset()
    except Exception:
        pass


@pytest.fixture
def internal_docs(tmp_chroma_client):
    """Empty internal_docs collection for each test, using a unique name for isolation."""
    unique_name = f"internal_docs_{uuid.uuid4().hex}"
    return tmp_chroma_client.get_or_create_collection(
        name=unique_name,
        metadata={"hnsw:space": "cosine"},
    )


@pytest.fixture
def sample_pdf_path(tmp_path):
    """Create a minimal digital PDF with two pages of real text.

    Uses insert_textbox (not insert_text) so long strings wrap within the page
    rather than being clipped at the right margin.
    """
    doc = fitz.open()
    page1 = doc.new_page()
    rect1 = fitz.Rect(50, 50, 545, 750)
    page1.insert_textbox(rect1, "Annual Revenue Report 2025. " + "Revenue data analysis. " * 30)
    page2 = doc.new_page()
    rect2 = fitz.Rect(50, 50, 545, 750)
    page2.insert_textbox(rect2, "Market Share Analysis. " + "Competitive landscape overview. " * 30)
    pdf_path = tmp_path / "sample.pdf"
    doc.save(str(pdf_path))
    doc.close()
    return pdf_path


@pytest.fixture
def scanned_pdf_path(tmp_path):
    """Create a PDF that looks scanned — pages with no text layer."""
    doc = fitz.open()
    doc.new_page()  # empty page — no text inserted
    doc.new_page()  # empty page
    pdf_path = tmp_path / "scanned.pdf"
    doc.save(str(pdf_path))
    doc.close()
    return pdf_path


# ---------------------------------------------------------------------------
# Phase 2: Company Identity fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def tmp_identity_db(tmp_path, monkeypatch):
    """Patch the identity store's singleton connection to None before each test.

    Creates a fresh SQLite file at tmp_path/identity_test.db so each test
    gets an isolated database without sharing state via the module-level _conn.

    Yields the Path to the temporary SQLite file.
    """
    import business_generator.identity.store as identity_store  # noqa: import may not exist yet
    monkeypatch.setattr(identity_store, "_conn", None, raising=False)
    db_path = tmp_path / "identity_test.db"
    yield db_path


def mock_llm_response(identity_dict: dict) -> MagicMock:
    """Return a MagicMock that mimics a litellm completion response.

    Usage:
        with patch("litellm.completion", return_value=mock_llm_response(VALID_IDENTITY_DICT)):
            result = generate_identity(...)
    """
    mock = MagicMock()
    mock.choices[0].message.content = json.dumps(identity_dict)
    return mock


@pytest.fixture
def populated_chroma():
    """In-memory ChromaDB collection pre-loaded with 3 sample document chunks.

    Yields the collection ready for use; resets the client after the test.
    """
    client = chromadb.EphemeralClient()
    collection = client.get_or_create_collection(
        name="test_internal_docs",
        metadata={"hnsw:space": "cosine"},
    )
    collection.add(
        ids=["chunk::0", "chunk::1", "chunk::2"],
        documents=[
            "Acme Corp provides enterprise SaaS solutions for project management.",
            "Our core product, Project Suite, helps SMBs streamline operations with AI-first tooling.",
            "Strategic priorities for 2025: expand SMB market share and launch AI features.",
        ],
        metadatas=[
            {"source": "annual_report.pdf"},
            {"source": "product_brief.docx"},
            {"source": "strategy_deck.pptx"},
        ],
    )
    yield collection
    try:
        client.reset()
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Phase 4: Market data fetcher fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def mock_newsapi_client():
    """MagicMock for NewsApiClient — returns a single article."""
    mock = MagicMock()
    mock.get_everything.return_value = {
        "articles": [
            {
                "title": "Test Article",
                "description": "Test article description for market research.",
                "url": "https://example.com/news/1",
                "publishedAt": "2026-03-15T00:00:00Z",
            }
        ],
        "totalResults": 1,
    }
    return mock


@pytest.fixture
def mock_reddit_instance():
    """AsyncMock for asyncpraw.Reddit — simulates a subreddit post search.

    Usage in tests:
        async with mock_reddit_instance as reddit:
            subreddit = await reddit.subreddit("investing")
            ...
    """
    from unittest.mock import AsyncMock

    post = MagicMock()
    post.title = "Test Reddit Post"
    post.selftext = "Test post content about market trends."
    post.score = 10
    post.url = "https://reddit.com/r/test/1"

    # asyncpraw subreddit.search is an async generator
    async def mock_search(*args, **kwargs):
        yield post

    mock_subreddit = AsyncMock()
    mock_subreddit.search = mock_search

    mock = AsyncMock()
    mock.subreddit = AsyncMock(return_value=mock_subreddit)
    return mock


@pytest.fixture
def sample_rss_xml():
    """RSS/Atom feed XML string with 2 entries for feedparser testing."""
    return """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Test Market Feed</title>
    <link>https://example.com/feed</link>
    <description>Market news for testing</description>
    <item>
      <title>Market Expansion Opportunities in ASEAN</title>
      <link>https://example.com/asean-expansion</link>
      <description>Analysis of Southeast Asian market opportunities for 2026.</description>
      <pubDate>Sun, 15 Mar 2026 10:00:00 +0000</pubDate>
    </item>
    <item>
      <title>Regional Economic Outlook Q1 2026</title>
      <link>https://example.com/q1-outlook</link>
      <description>GDP growth forecasts for emerging markets in Q1 2026.</description>
      <pubDate>Sat, 14 Mar 2026 08:00:00 +0000</pubDate>
    </item>
  </channel>
</rss>
"""


@pytest.fixture
def mock_edgar_company():  # noqa: this is the original fixture, unchanged
    """MagicMock for edgar.Company — returns a simple annual report text."""
    filing_obj = MagicMock()
    filing_obj.text = "Annual report content for testing. Revenue grew 15% year over year."

    filing = MagicMock()
    filing.obj = lambda: filing_obj

    filings_result = MagicMock()
    filings_result.latest = MagicMock(return_value=[filing])

    mock_company = MagicMock()
    mock_company.get_filings = MagicMock(return_value=filings_result)
    return mock_company


# ---------------------------------------------------------------------------
# Phase 5: Score fusion fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def market_data(tmp_chroma_client):
    """Empty market_data collection for each test, using a unique name for isolation."""
    unique_name = f"market_data_{uuid.uuid4().hex}"
    return tmp_chroma_client.get_or_create_collection(
        name=unique_name,
        metadata={"hnsw:space": "cosine"},
    )


@pytest.fixture
def chroma_dual_collections(tmp_chroma_client):
    """Returns (internal_col, market_col) both pre-populated with 3 chunks each."""
    internal_col = tmp_chroma_client.get_or_create_collection(
        name=f"internal_docs_{uuid.uuid4().hex}",
        metadata={"hnsw:space": "cosine"},
    )
    market_col = tmp_chroma_client.get_or_create_collection(
        name=f"market_data_{uuid.uuid4().hex}",
        metadata={"hnsw:space": "cosine"},
    )
    internal_col.add(
        ids=["int::chunk::0", "int::chunk::1", "int::chunk::2"],
        documents=[
            "Acme Corp annual revenue grew 15% in 2025.",
            "Product Suite market penetration reached 30% in SMB segment.",
            "Strategic priority: expand into APAC region by Q3 2026.",
        ],
        metadatas=[
            {"source_url": "annual_report.pdf", "doc_id": "int::0"},
            {"source_url": "product_brief.docx", "doc_id": "int::1"},
            {"source_url": "strategy_deck.pdf", "doc_id": "int::2"},
        ],
    )
    market_col.add(
        ids=["news::0::chunk::0", "news::0::chunk::1", "news::0::chunk::2"],
        documents=[
            "Tech sector growth accelerates with AI adoption across SMBs.",
            "Market analysts predict 20% SaaS growth in 2026.",
            "Enterprise software spending to reach $1T by 2027.",
        ],
        metadatas=[
            {"source": "news", "source_url": "https://example.com/1"},
            {"source": "news", "source_url": "https://example.com/2"},
            {"source": "news", "source_url": "https://example.com/3"},
        ],
    )
    return internal_col, market_col
