from __future__ import annotations

import chromadb
from business_generator.config import DB_PATH

_client: chromadb.PersistentClient | None = None


def get_client() -> chromadb.PersistentClient:
    """Singleton PersistentClient — created once, reused per process (not per request)."""
    global _client
    if _client is None:
        DB_PATH.mkdir(parents=True, exist_ok=True)
        _client = chromadb.PersistentClient(path=str(DB_PATH))
    return _client


def get_or_create_internal_docs_collection(client: chromadb.PersistentClient | None = None):
    """
    Return the internal_docs collection, creating with cosine distance if absent.
    CRITICAL: hnsw:space="cosine" cannot be changed after creation (Phase 5 requires cosine).
    Default embedding: all-MiniLM-L6-v2 via ChromaDB's built-in SentenceTransformer EF.
    """
    c = client or get_client()
    return c.get_or_create_collection(
        name="internal_docs",
        metadata={"hnsw:space": "cosine"},
    )


def build_metadata(
    doc_id: str,
    filename: str,
    source_type: str,
    chunk_index: int,
    total_chunks: int,
    ingested_at: str,
    page_or_row: int = 0,
    source_url: str = "",
) -> dict:
    """
    Build a ChromaDB-safe metadata dict. All values are str/int/float/bool — never None
    (ChromaDB raises ValueError on None metadata values — research pitfall 1).
    """
    return {
        "doc_id": doc_id,
        "filename": filename,
        "source_type": source_type,
        "source_url": source_url,   # "" for non-web sources (not None)
        "page_or_row": page_or_row,
        "ingested_at": ingested_at,
        "chunk_index": chunk_index,
        "total_chunks": total_chunks,
    }


def store_chunks(
    collection,
    doc_id: str,
    chunks: list[str],
    metadatas: list[dict],
) -> None:
    """Store chunks into collection. IDs use format: '{doc_id}::chunk::{i}'."""
    if not chunks:
        return
    ids = [f"{doc_id}::chunk::{i}" for i in range(len(chunks))]
    collection.add(ids=ids, documents=chunks, metadatas=metadatas)


def list_documents(collection) -> list[dict]:
    """Return one summary row per unique doc_id. O(n chunks) — acceptable for v1 corpus sizes."""
    result = collection.get(include=["metadatas"])
    seen: dict[str, dict] = {}
    for meta in result["metadatas"] or []:
        doc_id = meta["doc_id"]
        if doc_id not in seen:
            seen[doc_id] = {
                "doc_id": doc_id,
                "filename": meta["filename"],
                "source_type": meta["source_type"],
                "ingested_at": meta["ingested_at"],
                "total_chunks": meta["total_chunks"],
                "source_url": meta.get("source_url", ""),
            }
    return list(seen.values())


def delete_document(collection, doc_id: str) -> int:
    """Remove all chunks for doc_id. Returns count deleted."""
    result = collection.get(where={"doc_id": doc_id}, include=[])
    if result["ids"]:
        collection.delete(where={"doc_id": doc_id})
    return len(result["ids"])


def get_or_create_market_data_collection(client: chromadb.PersistentClient | None = None):
    """
    Return the market_data collection, creating with cosine distance if absent.
    CRITICAL: hnsw:space="cosine" required — Phase 5 score fusion uses cosine on both collections.
    """
    c = client or get_client()
    return c.get_or_create_collection(
        name="market_data",
        metadata={"hnsw:space": "cosine"},
    )
