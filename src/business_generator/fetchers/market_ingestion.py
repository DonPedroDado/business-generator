from __future__ import annotations

from business_generator.fetchers.base import FetchResult, FetchStatus
from business_generator.ingestion.chunker import chunk_text

# Sources in fixed canonical order for source-status table
_ALL_SOURCES = ["newsapi", "yfinance", "reddit", "edgar", "rss", "trends"]


def ingest_fetch_results(
    results: list[FetchResult],
    collection,
) -> dict[str, int]:
    """
    Chunk and store all successful FetchResult documents into the market_data collection.
    Returns dict: {source_name: chunks_stored_count}.
    FAILED and SKIPPED sources contribute 0 chunks and are not stored.
    """
    source_chunk_counts: dict[str, int] = {}
    for result in results:
        source = result.source
        if result.status in (FetchStatus.FAILED, FetchStatus.SKIPPED):
            source_chunk_counts[source] = 0
            continue
        total_chunks_stored = 0
        for doc_index, (doc_text, doc_meta) in enumerate(zip(result.documents, result.metadatas)):
            chunks = chunk_text(doc_text)
            if not chunks:
                continue
            ids, chunk_docs, chunk_metas = [], [], []
            for chunk_index, chunk in enumerate(chunks):
                chunk_id = f"{source}::{doc_index}::chunk::{chunk_index}"
                # Build ChromaDB-safe metadata — no None values
                meta = {k: v for k, v in doc_meta.items() if v is not None}
                meta.update({
                    "collection": "market_data",
                    "chunk_index": chunk_index,
                    "total_chunks": len(chunks),
                    "source": source,
                })
                # Ensure string-typed fields default to "" not None
                for field in ("source_url", "title", "published_at"):
                    if field not in meta:
                        meta[field] = ""
                ids.append(chunk_id)
                chunk_docs.append(chunk)
                chunk_metas.append(meta)
            if ids:
                collection.add(ids=ids, documents=chunk_docs, metadatas=chunk_metas)
                total_chunks_stored += len(ids)
        source_chunk_counts[source] = total_chunks_stored
    return source_chunk_counts


def build_source_status_table(results: list[FetchResult]) -> list[dict]:
    """
    Build the source-status table for the report header.
    Always returns exactly one entry per configured source.
    Each entry: {"source": str, "status": str, "items": int, "error": str}
    status values: "fetched", "failed", "skipped", "partial"
    """
    result_map = {r.source: r for r in results}
    table = []
    for source in _ALL_SOURCES:
        if source not in result_map:
            table.append({"source": source, "status": "skipped", "items": 0, "error": "not configured"})
            continue
        r = result_map[source]
        status_str = {
            FetchStatus.SUCCESS: "fetched",
            FetchStatus.PARTIAL: "partial",
            FetchStatus.FAILED: "failed",
            FetchStatus.SKIPPED: "skipped",
        }.get(r.status, "unknown")
        table.append({
            "source": source,
            "status": status_str,
            "items": r.items_fetched,
            "error": r.error or "",
        })
    return table
