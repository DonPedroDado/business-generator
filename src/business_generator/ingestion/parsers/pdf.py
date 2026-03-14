"""
PDF ingestion parser using pymupdf4llm as the primary extractor.

Strategy:
- pymupdf4llm.to_markdown(page_chunks=True) provides page-level Markdown chunks
- pdfplumber table fallback for sparse pages (handles table-heavy financial pages like 10-Ks)
- Scanned PDF detection via total word count < 20 across all pages
- Page-level chunks (no within-page splitting in v1 — pages are natural PDF boundaries)
- Overlap is NOT applied between page-level chunks (overlap is for paragraph-level chunking)
"""
from __future__ import annotations

import pymupdf4llm
import pdfplumber
from pathlib import Path

from business_generator.ingestion.pipeline import IngestResult, IngestStatus
from business_generator.ingestion.chunker import is_valid_chunk, token_count
from business_generator.ingestion.store import (
    get_or_create_internal_docs_collection, store_chunks, build_metadata
)
from business_generator.ingestion.duplicate import compute_doc_id, replace_if_exists, now_iso


def ingest_pdf(path: str | Path, filename: str | None = None) -> IngestResult:
    """
    Ingest a PDF file into the internal_docs ChromaDB collection.

    Returns IngestResult with status SUCCESS, PARTIAL, or FAILURE.
    Never raises — all errors are captured in IngestResult.error.
    """
    path = Path(path)
    filename = filename or path.name
    file_bytes = path.read_bytes()
    doc_id = compute_doc_id(file_bytes)

    collection = get_or_create_internal_docs_collection()

    # --- Parse ---
    try:
        page_chunks = pymupdf4llm.to_markdown(str(path), page_chunks=True)
    except Exception as e:
        # Covers password-protected PDFs and corrupt files
        error_msg = str(e)
        if "password" in error_msg.lower() or "encrypted" in error_msg.lower():
            error_msg = "This PDF is password-protected and cannot be ingested."
        return IngestResult(
            status=IngestStatus.FAILURE,
            doc_id=doc_id,
            filename=filename,
            chunks_stored=0,
            chunks_discarded=0,
            error=error_msg,
        )

    # --- Scanned PDF detection (locked decision) ---
    # If total word count across all pages < 20, treat as scanned image PDF
    total_words = sum(len(c.get("text", "").split()) for c in page_chunks)
    if total_words < 20:
        return IngestResult(
            status=IngestStatus.FAILURE,
            doc_id=doc_id,
            filename=filename,
            chunks_stored=0,
            chunks_discarded=0,
            error=(
                "This PDF appears to be a scanned image and requires OCR, "
                "which is not supported in v1."
            ),
        )

    # --- Per-page chunking with pdfplumber table fallback ---
    valid_chunks: list[str] = []
    valid_metas: list[dict] = []
    warnings: list[str] = []
    discarded = 0
    ingested_at = now_iso()

    for page_chunk in page_chunks:
        page_num = page_chunk.get("metadata", {}).get("page", 0)
        text = page_chunk.get("text", "").strip()

        # Try pdfplumber table extraction if pymupdf4llm text is sparse
        # (handles table-heavy pages in 10-K financial reports)
        if token_count(text) < 20:
            table_text = _extract_tables_from_page(str(path), page_num)
            if table_text:
                text = table_text

        if not is_valid_chunk(text):
            warnings.append(f"Page {page_num}: text below quality threshold — skipped")
            discarded += 1
            continue

        valid_chunks.append(text)
        valid_metas.append(build_metadata(
            doc_id=doc_id,
            filename=filename,
            source_type="pdf",
            chunk_index=len(valid_chunks) - 1,
            total_chunks=0,   # updated after loop
            ingested_at=ingested_at,
            page_or_row=page_num,
        ))

    # Update total_chunks in all metadata entries
    total = len(valid_chunks)
    for m in valid_metas:
        m["total_chunks"] = total

    # --- Minimum success threshold (Claude's discretion per CONTEXT.md) ---
    # Documents 1-4 pages: 0 valid chunks → FAILURE
    # Documents 5+ pages: fewer than 10% valid chunks → FAILURE
    total_pages = len(page_chunks)
    if total == 0:
        return IngestResult(
            status=IngestStatus.FAILURE,
            doc_id=doc_id,
            filename=filename,
            chunks_stored=0,
            chunks_discarded=discarded,
            warnings=warnings,
            error=f"No valid content could be extracted from '{filename}'.",
        )
    if total_pages >= 5 and total < max(1, total_pages // 10):
        return IngestResult(
            status=IngestStatus.FAILURE,
            doc_id=doc_id,
            filename=filename,
            chunks_stored=0,
            chunks_discarded=discarded,
            warnings=warnings,
            error=(
                f"Fewer than 10% of pages yielded valid content "
                f"({total}/{total_pages} pages). Ingestion rejected."
            ),
        )

    # --- Store (replace if duplicate) ---
    replace_if_exists(collection, doc_id)
    store_chunks(collection, doc_id, valid_chunks, valid_metas)

    status = IngestStatus.SUCCESS if not warnings else IngestStatus.PARTIAL
    return IngestResult(
        status=status,
        doc_id=doc_id,
        filename=filename,
        chunks_stored=total,
        chunks_discarded=discarded,
        warnings=warnings,
    )


def _extract_tables_from_page(path: str, page_number: int) -> str:
    """
    Use pdfplumber to extract tables from a specific page.
    Returns formatted table text or empty string if no tables found.
    Page numbers from pymupdf4llm metadata are 0-indexed; pdfplumber pages list is also 0-indexed.
    """
    try:
        with pdfplumber.open(path) as pdf:
            if page_number >= len(pdf.pages):
                return ""
            page = pdf.pages[page_number]
            tables = page.extract_tables()
            if not tables:
                return ""
            parts = []
            for table in tables:
                if not table:
                    continue
                rows = []
                for row in table:
                    cleaned = [str(cell or "") for cell in row]
                    rows.append(" | ".join(cleaned))
                parts.append("TABLE:\n" + "\n".join(rows))
            return "\n\n".join(parts)
    except Exception:
        return ""
