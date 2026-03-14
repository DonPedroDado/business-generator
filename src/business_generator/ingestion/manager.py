from pathlib import Path
from typing import Union

from business_generator.ingestion.pipeline import IngestResult, IngestStatus
from business_generator.ingestion.store import (
    get_or_create_internal_docs_collection,
    list_documents,
    delete_document,
)

# Extension dispatch table — extend here when new parsers are added in future phases
_EXTENSION_DISPATCH = {
    ".pdf": "_ingest_pdf",
    ".xlsx": "_ingest_xlsx",
    ".xls": "_ingest_xlsx",    # treat .xls as xlsx attempt (openpyxl handles some .xls)
    ".csv": "_ingest_csv",
    ".docx": "_ingest_docx",
    ".doc": "_ingest_docx",    # python-docx handles .doc via same API
}


def _is_url(value: str) -> bool:
    return value.startswith("http://") or value.startswith("https://")


def _ingest_pdf(path: Path, filename: str) -> IngestResult:
    from business_generator.ingestion.parsers.pdf import ingest_pdf
    return ingest_pdf(path, filename)


def _ingest_xlsx(path: Path, filename: str) -> IngestResult:
    from business_generator.ingestion.parsers.spreadsheet import ingest_xlsx
    return ingest_xlsx(path, filename)


def _ingest_csv(path: Path, filename: str) -> IngestResult:
    from business_generator.ingestion.parsers.spreadsheet import ingest_csv
    return ingest_csv(path, filename)


def _ingest_docx(path: Path, filename: str) -> IngestResult:
    from business_generator.ingestion.parsers.docx import ingest_docx
    return ingest_docx(path, filename)


def _ingest_url_str(url: str) -> IngestResult:
    from business_generator.ingestion.parsers.web import ingest_url
    return ingest_url(url)


def ingest(path: Union[str, Path, None] = None, url: str | None = None) -> IngestResult:
    """
    Dispatch ingestion to the correct parser.

    Args:
        path: Local file path (PDF, XLSX, CSV, DOCX). Mutually exclusive with url.
        url: Website URL to crawl. Mutually exclusive with path.

    Returns:
        IngestResult with status, chunk counts, and warnings/errors.
    """
    # Accept path as URL string (convenience — detect by scheme)
    if path is not None and url is None and isinstance(path, str) and _is_url(path):
        url = path
        path = None

    if url is not None:
        return _ingest_url_str(url)

    if path is None:
        return IngestResult(
            status=IngestStatus.FAILURE,
            doc_id="",
            filename="",
            chunks_stored=0,
            chunks_discarded=0,
            error="ingest() requires either 'path' or 'url' argument.",
        )

    path = Path(path)
    filename = path.name
    ext = path.suffix.lower()

    handler_name = _EXTENSION_DISPATCH.get(ext)
    if handler_name is None:
        return IngestResult(
            status=IngestStatus.FAILURE,
            doc_id="",
            filename=filename,
            chunks_stored=0,
            chunks_discarded=0,
            error=(
                f"Unsupported file type: '{ext}'. "
                f"Supported: {', '.join(sorted(_EXTENSION_DISPATCH.keys()))} and URLs."
            ),
        )

    handler = globals()[handler_name]
    return handler(path, filename)


def list_ingested_documents() -> list[dict]:
    """
    Return a summary of all ingested documents.

    Each entry: {"doc_id", "filename", "source_type", "ingested_at", "total_chunks", "source_url"}
    Returns empty list if no documents have been ingested.
    """
    collection = get_or_create_internal_docs_collection()
    return list_documents(collection)


def remove_document(doc_id: str) -> int:
    """
    Remove a document and all its chunks from the internal_docs collection.

    Args:
        doc_id: The "sha256:<hex>" identifier from IngestResult.doc_id or list_ingested_documents().

    Returns:
        Number of chunks deleted. Returns 0 if doc_id not found (does not raise).
    """
    collection = get_or_create_internal_docs_collection()
    return delete_document(collection, doc_id)
