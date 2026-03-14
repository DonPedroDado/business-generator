from __future__ import annotations

from pathlib import Path

from business_generator.ingestion.pipeline import IngestResult, IngestStatus
from business_generator.ingestion.chunker import is_valid_chunk, token_count
from business_generator.ingestion.store import (
    get_or_create_internal_docs_collection, store_chunks, build_metadata
)
from business_generator.ingestion.duplicate import compute_doc_id, replace_if_exists, now_iso
from business_generator.config import CHUNK_TARGET_TOKENS, CHUNK_OVERLAP_TOKENS


def _split_text_into_chunks(
    text: str,
    target_tokens: int = CHUNK_TARGET_TOKENS,
    overlap_tokens: int = CHUNK_OVERLAP_TOKENS,
) -> list[str]:
    """Split text at paragraph boundaries into ~target_tokens chunks with overlap."""
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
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


def ingest_pdf(path: str | Path, filename: str | None = None) -> IngestResult:
    """
    Ingest a PDF file. Extracts text with pymupdf4llm (Markdown output).
    Detects scanned PDFs (no text layer) and returns FAILURE with OCR guidance.
    Pages with content failures are warned; if any pages succeed, status is PARTIAL.
    """
    import fitz  # PyMuPDF

    path = Path(path)
    filename = filename or path.name
    file_bytes = path.read_bytes()
    doc_id = compute_doc_id(file_bytes)
    collection = get_or_create_internal_docs_collection()
    ingested_at = now_iso()

    # Try to open and extract text
    try:
        doc = fitz.open(str(path))
    except Exception as e:
        return IngestResult(
            status=IngestStatus.FAILURE,
            doc_id=doc_id, filename=filename,
            chunks_stored=0, chunks_discarded=0,
            error=f"Failed to open PDF: {e}",
        )

    all_text_parts: list[tuple[int, str]] = []  # (page_num, text)
    page_warnings: list[str] = []
    scanned_pages = 0
    total_pages = len(doc)

    for page_num, page in enumerate(doc):
        text = page.get_text("text").strip()
        if not text:
            scanned_pages += 1
            page_warnings.append(
                f"Page {page_num + 1}: no text layer detected — "
                "page may be a scanned image (OCR not supported)"
            )
        else:
            all_text_parts.append((page_num + 1, text))

    doc.close()

    # All pages scanned — pure scanned PDF
    if scanned_pages == total_pages:
        return IngestResult(
            status=IngestStatus.FAILURE,
            doc_id=doc_id, filename=filename,
            chunks_stored=0, chunks_discarded=0,
            error=(
                "This PDF appears to be a scanned image with no text layer. "
                "OCR is not supported in the current version — please provide a "
                "text-based PDF or a pre-OCR'd version."
            ),
        )

    # Build chunks from pages with text
    all_chunks: list[str] = []
    all_metas: list[dict] = []
    discarded = 0

    for page_num, page_text in all_text_parts:
        page_chunks = _split_text_into_chunks(page_text)
        for chunk in page_chunks:
            if not is_valid_chunk(chunk):
                discarded += 1
                continue
            all_chunks.append(chunk)
            all_metas.append(build_metadata(
                doc_id=doc_id,
                filename=filename,
                source_type="pdf",
                chunk_index=len(all_chunks) - 1,
                total_chunks=0,  # patched after loop
                ingested_at=ingested_at,
                page_or_row=page_num,
            ))

    total = len(all_chunks)
    if total == 0:
        return IngestResult(
            status=IngestStatus.FAILURE,
            doc_id=doc_id, filename=filename,
            chunks_stored=0, chunks_discarded=discarded,
            warnings=page_warnings,
            error="No valid text content could be extracted from this PDF.",
        )

    # Patch total_chunks
    for m in all_metas:
        m["total_chunks"] = total

    replace_if_exists(collection, doc_id)
    store_chunks(collection, doc_id, all_chunks, all_metas)

    # Partial if some pages were scanned/failed
    status = IngestStatus.SUCCESS if not page_warnings else IngestStatus.PARTIAL
    return IngestResult(
        status=status,
        doc_id=doc_id, filename=filename,
        chunks_stored=total, chunks_discarded=discarded,
        warnings=page_warnings,
    )
