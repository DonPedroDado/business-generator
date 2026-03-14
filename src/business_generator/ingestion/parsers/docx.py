from docx import Document
from pathlib import Path
from business_generator.ingestion.pipeline import IngestResult, IngestStatus
from business_generator.ingestion.chunker import is_valid_chunk, token_count
from business_generator.ingestion.store import (
    get_or_create_internal_docs_collection, store_chunks, build_metadata
)
from business_generator.ingestion.duplicate import compute_doc_id, replace_if_exists, now_iso
from business_generator.config import CHUNK_TARGET_TOKENS, CHUNK_OVERLAP_TOKENS


def _accumulate_paragraph_chunks(
    paragraphs: list[str],
    target_tokens: int = CHUNK_TARGET_TOKENS,
    overlap_tokens: int = CHUNK_OVERLAP_TOKENS,
) -> list[tuple[str, int]]:
    """
    Group paragraphs into ~target_tokens chunks with overlap.
    Returns list of (chunk_text, first_paragraph_index).
    """
    chunks: list[tuple[str, int]] = []
    current_parts: list[str] = []
    current_tokens = 0
    start_idx = 0
    overlap_tail: str = ""

    for para_idx, para in enumerate(paragraphs):
        para_tokens = token_count(para)
        if current_tokens + para_tokens > target_tokens and current_parts:
            chunk_text = overlap_tail + "\n\n".join(current_parts)
            chunks.append((chunk_text, start_idx))
            # Overlap: take last ~overlap_tokens worth of text as tail
            combined = "\n\n".join(current_parts)
            words = combined.split()
            overlap_word_count = max(1, overlap_tokens * 3 // 4)
            overlap_tail = " ".join(words[-overlap_word_count:]) + "\n\n" if words else ""
            current_parts = [para]
            current_tokens = para_tokens
            start_idx = para_idx
        else:
            current_parts.append(para)
            current_tokens += para_tokens

    if current_parts:
        chunk_text = overlap_tail + "\n\n".join(current_parts)
        chunks.append((chunk_text, start_idx))

    return chunks


def ingest_docx(path: str | Path, filename: str | None = None) -> IngestResult:
    """
    Ingest a DOCX file. Extracts paragraphs and tables with structure preserved.
    Paragraphs are grouped into ~512-token chunks with 50-token overlap.
    Table rows are stored as individual chunks.
    """
    path = Path(path)
    filename = filename or path.name
    file_bytes = path.read_bytes()
    doc_id = compute_doc_id(file_bytes)
    collection = get_or_create_internal_docs_collection()
    ingested_at = now_iso()

    try:
        doc = Document(str(path))
    except Exception as e:
        return IngestResult(
            status=IngestStatus.FAILURE,
            doc_id=doc_id, filename=filename,
            chunks_stored=0, chunks_discarded=0,
            error=f"Failed to open DOCX file: {e}",
        )

    all_chunks: list[str] = []
    all_metas: list[dict] = []
    all_warnings: list[str] = []
    discarded = 0

    # --- Paragraph extraction ---
    raw_paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    para_chunks = _accumulate_paragraph_chunks(raw_paragraphs)

    for chunk_text, para_start_idx in para_chunks:
        if not is_valid_chunk(chunk_text):
            all_warnings.append(
                f"Paragraph block at ~para {para_start_idx}: below quality threshold — skipped"
            )
            discarded += 1
            continue
        all_chunks.append(chunk_text)
        all_metas.append(build_metadata(
            doc_id=doc_id,
            filename=filename,
            source_type="docx",
            chunk_index=len(all_chunks) - 1,
            total_chunks=0,
            ingested_at=ingested_at,
            page_or_row=para_start_idx,
        ))

    # --- Table extraction ---
    for table_idx, table in enumerate(doc.tables):
        rows = table.rows
        if not rows:
            continue
        header_cells = [cell.text.strip() for cell in rows[0].cells]
        header_line = "TABLE HEADERS: " + " | ".join(header_cells)

        for row_idx, row in enumerate(rows):
            cells = [cell.text.strip() for cell in row.cells]
            if row_idx == 0:
                chunk_text = "TABLE HEADERS: " + " | ".join(cells)
            else:
                chunk_text = f"{header_line}\nTABLE ROW: " + " | ".join(cells)

            if not is_valid_chunk(chunk_text):
                discarded += 1
                continue
            all_chunks.append(chunk_text)
            all_metas.append(build_metadata(
                doc_id=doc_id,
                filename=filename,
                source_type="docx",
                chunk_index=len(all_chunks) - 1,
                total_chunks=0,
                ingested_at=ingested_at,
                page_or_row=row_idx,
            ))

    total = len(all_chunks)
    if total == 0:
        return IngestResult(
            status=IngestStatus.FAILURE,
            doc_id=doc_id, filename=filename,
            chunks_stored=0, chunks_discarded=discarded,
            warnings=all_warnings,
            error="No valid content could be extracted from the DOCX file.",
        )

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
