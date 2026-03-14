import uuid
import pytest
import chromadb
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
