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
