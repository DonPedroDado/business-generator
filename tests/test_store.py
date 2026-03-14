import pytest
from business_generator.ingestion.store import (
    store_chunks, list_documents, delete_document, build_metadata
)
from business_generator.ingestion.duplicate import compute_doc_id, replace_if_exists, now_iso


def _make_meta(doc_id, filename, source_type, chunk_index, total_chunks):
    return build_metadata(
        doc_id=doc_id,
        filename=filename,
        source_type=source_type,
        chunk_index=chunk_index,
        total_chunks=total_chunks,
        ingested_at=now_iso(),
    )


def test_list_documents_empty(internal_docs):
    assert list_documents(internal_docs) == []


def test_list_documents_returns_one_row_per_doc_id(internal_docs):
    doc_id = compute_doc_id(b"test content for listing")
    chunks = ["chunk one about market trends", "chunk two about revenue data"]
    metas = [_make_meta(doc_id, "report.pdf", "pdf", i, 2) for i in range(2)]
    store_chunks(internal_docs, doc_id, chunks, metas)

    docs = list_documents(internal_docs)
    assert len(docs) == 1
    assert docs[0]["doc_id"] == doc_id
    assert docs[0]["filename"] == "report.pdf"


def test_delete_document_removes_all_chunks(internal_docs):
    doc_id = compute_doc_id(b"deletable document content")
    chunks = ["chunk A revenue", "chunk B market", "chunk C growth analysis"]
    metas = [_make_meta(doc_id, "del.pdf", "pdf", i, 3) for i in range(3)]
    store_chunks(internal_docs, doc_id, chunks, metas)

    count = delete_document(internal_docs, doc_id)
    assert count == 3
    assert list_documents(internal_docs) == []


def test_delete_nonexistent_document_returns_zero(internal_docs):
    fake_doc_id = compute_doc_id(b"not ingested")
    assert delete_document(internal_docs, fake_doc_id) == 0


def test_duplicate_replace(internal_docs):
    """Re-ingesting same content replaces old chunks — not accumulates."""
    content = b"company annual report 2025 content"
    doc_id = compute_doc_id(content)

    # First ingestion — 2 chunks
    chunks_v1 = ["original chunk one revenue data", "original chunk two market share"]
    metas_v1 = [_make_meta(doc_id, "report.pdf", "pdf", i, 2) for i in range(2)]
    store_chunks(internal_docs, doc_id, chunks_v1, metas_v1)
    assert len(list_documents(internal_docs)) == 1

    # Second ingestion of same content — replace old chunks first
    deleted = replace_if_exists(internal_docs, doc_id)
    assert deleted == 2

    # Re-ingest with 3 chunks (updated version)
    chunks_v2 = ["updated chunk one", "updated chunk two revenue", "updated chunk three growth"]
    metas_v2 = [_make_meta(doc_id, "report.pdf", "pdf", i, 3) for i in range(3)]
    store_chunks(internal_docs, doc_id, chunks_v2, metas_v2)

    # Must have exactly 3 chunks (not 5 = 2 old + 3 new)
    result = internal_docs.get(where={"doc_id": doc_id}, include=["documents"])
    assert len(result["ids"]) == 3


def test_compute_doc_id_deterministic():
    assert compute_doc_id(b"hello") == compute_doc_id(b"hello")


def test_compute_doc_id_content_sensitive():
    assert compute_doc_id(b"hello") != compute_doc_id(b"world")


def test_metadata_has_no_none_values(internal_docs):
    """ChromaDB raises ValueError on None metadata — ensure build_metadata never produces None."""
    meta = build_metadata(
        doc_id="sha256:abc",
        filename="test.pdf",
        source_type="pdf",
        chunk_index=0,
        total_chunks=1,
        ingested_at=now_iso(),
        # source_url omitted — should default to ""
    )
    for key, val in meta.items():
        assert val is not None, f"Metadata key '{key}' is None — ChromaDB will reject this"
