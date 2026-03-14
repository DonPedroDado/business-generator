import openpyxl
import pandas as pd
from pathlib import Path
from business_generator.ingestion.pipeline import IngestResult, IngestStatus
from business_generator.ingestion.chunker import is_valid_chunk
from business_generator.ingestion.store import (
    get_or_create_internal_docs_collection, store_chunks, build_metadata
)
from business_generator.ingestion.duplicate import compute_doc_id, replace_if_exists, now_iso


def _row_to_chunk(headers: list[str], row_values: list[str]) -> str:
    header_line = "HEADERS: " + " | ".join(headers)
    row_line = "ROW: " + " | ".join(row_values)
    return f"{header_line}\n{row_line}"


def _ingest_from_chunks(
    chunks: list[str],
    row_indices: list[int],
    doc_id: str,
    filename: str,
    source_type: str,
    collection,
    ingested_at: str,
) -> tuple[int, int, list[str]]:
    """Filter by quality gate, build metadata, store. Returns (stored, discarded, warnings)."""
    valid_chunks, valid_metas, warnings, discarded = [], [], [], 0

    for chunk, row_idx in zip(chunks, row_indices):
        if not is_valid_chunk(chunk):
            warnings.append(f"Row {row_idx}: content below quality threshold — skipped")
            discarded += 1
            continue
        valid_chunks.append(chunk)
        valid_metas.append(build_metadata(
            doc_id=doc_id,
            filename=filename,
            source_type=source_type,
            chunk_index=len(valid_chunks) - 1,
            total_chunks=0,   # patched after loop
            ingested_at=ingested_at,
            page_or_row=row_idx,
        ))

    total = len(valid_chunks)
    for m in valid_metas:
        m["total_chunks"] = total

    if valid_chunks:
        replace_if_exists(collection, doc_id)
        store_chunks(collection, doc_id, valid_chunks, valid_metas)

    return total, discarded, warnings


def ingest_xlsx(path: str | Path, filename: str | None = None) -> IngestResult:
    """
    Ingest all sheets from an XLSX file.
    Each data row becomes one chunk with header row prepended.
    """
    path = Path(path)
    filename = filename or path.name
    file_bytes = path.read_bytes()
    doc_id = compute_doc_id(file_bytes)
    collection = get_or_create_internal_docs_collection()
    ingested_at = now_iso()

    try:
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    except Exception as e:
        return IngestResult(
            status=IngestStatus.FAILURE,
            doc_id=doc_id, filename=filename,
            chunks_stored=0, chunks_discarded=0,
            error=f"Failed to open XLSX file: {e}",
        )

    all_warnings: list[str] = []
    total_stored, total_discarded = 0, 0

    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            continue
        headers = [str(h) if h is not None else "" for h in rows[0]]
        sheet_label = f"{filename}::{sheet_name}" if len(wb.sheetnames) > 1 else filename

        chunks, row_indices = [], []
        for row_idx, row in enumerate(rows[1:], start=2):  # 2 = 1-indexed data rows
            values = [str(v) if v is not None else "" for v in row]
            chunk = _row_to_chunk(headers, values)
            chunks.append(chunk)
            row_indices.append(row_idx)

        stored, discarded, warnings = _ingest_from_chunks(
            chunks, row_indices, doc_id, sheet_label, "xlsx", collection, ingested_at
        )
        total_stored += stored
        total_discarded += discarded
        all_warnings.extend(warnings)

    wb.close()

    if total_stored == 0:
        return IngestResult(
            status=IngestStatus.FAILURE,
            doc_id=doc_id, filename=filename,
            chunks_stored=0, chunks_discarded=total_discarded,
            warnings=all_warnings,
            error="No valid rows could be extracted from the spreadsheet.",
        )

    status = IngestStatus.SUCCESS if not all_warnings else IngestStatus.PARTIAL
    return IngestResult(
        status=status,
        doc_id=doc_id, filename=filename,
        chunks_stored=total_stored, chunks_discarded=total_discarded,
        warnings=all_warnings,
    )


def ingest_csv(path: str | Path, filename: str | None = None) -> IngestResult:
    """
    Ingest a CSV file.
    Each data row becomes one chunk with header row prepended.
    """
    path = Path(path)
    filename = filename or path.name
    file_bytes = path.read_bytes()
    doc_id = compute_doc_id(file_bytes)
    collection = get_or_create_internal_docs_collection()
    ingested_at = now_iso()

    try:
        df = pd.read_csv(path, dtype=str, encoding_errors="replace")
    except Exception as e:
        return IngestResult(
            status=IngestStatus.FAILURE,
            doc_id=doc_id, filename=filename,
            chunks_stored=0, chunks_discarded=0,
            error=f"Failed to parse CSV file: {e}",
        )

    if df.empty or len(df.columns) == 0:
        return IngestResult(
            status=IngestStatus.FAILURE,
            doc_id=doc_id, filename=filename,
            chunks_stored=0, chunks_discarded=0,
            error="CSV file is empty or has no columns.",
        )

    headers = [str(c) for c in df.columns]
    chunks, row_indices = [], []
    for row_idx, (_, row) in enumerate(df.iterrows(), start=2):
        values = [str(v) if pd.notna(v) else "" for v in row]
        chunks.append(_row_to_chunk(headers, values))
        row_indices.append(row_idx)

    stored, discarded, warnings = _ingest_from_chunks(
        chunks, row_indices, doc_id, filename, "csv", collection, ingested_at
    )

    if stored == 0:
        return IngestResult(
            status=IngestStatus.FAILURE,
            doc_id=doc_id, filename=filename,
            chunks_stored=0, chunks_discarded=discarded,
            warnings=warnings,
            error="No valid rows could be extracted from the CSV.",
        )

    status = IngestStatus.SUCCESS if not warnings else IngestStatus.PARTIAL
    return IngestResult(
        status=status,
        doc_id=doc_id, filename=filename,
        chunks_stored=stored, chunks_discarded=discarded,
        warnings=warnings,
    )
