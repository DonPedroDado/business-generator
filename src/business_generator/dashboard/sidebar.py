"""Sidebar UI for the Business Generator dashboard.

Provides:
    render_docs_section() -- document upload + file list UI
    _translate_error()    -- human-readable error mapping for ingest failures
"""

from __future__ import annotations

import os
import tempfile

import streamlit as st

from business_generator.ingestion.manager import ingest, list_ingested_documents, remove_document
from business_generator.ingestion.pipeline import IngestStatus


# ---------------------------------------------------------------------------
# Error translation
# ---------------------------------------------------------------------------

_SCANNED_MSG = "PDF appears to be a scanned image — text extraction failed. Try a text-based PDF."
_UNSUPPORTED_MSG = "File type not supported. Use PDF, DOCX, XLSX, or CSV."
_PERMISSION_MSG = "Could not read the file — check file permissions."


def _translate_error(error: str | None) -> str:
    """Translate a raw ingest error string into a plain-language message.

    Args:
        error: The raw error string from IngestResult.error, or None.

    Returns:
        A human-readable error string suitable for display in the UI.
    """
    if error is None:
        return "Unknown error"

    lower = error.lower()

    if "scanned" in lower or "word count" in lower:
        return _SCANNED_MSG

    if "unsupported file type" in lower:
        return _UNSUPPORTED_MSG

    if "permission" in lower:
        return _PERMISSION_MSG

    # Unrecognised or empty — return as-is
    return error


# ---------------------------------------------------------------------------
# Documents section
# ---------------------------------------------------------------------------

def render_docs_section() -> None:
    """Render the Documents section in the Streamlit sidebar.

    Provides:
    - Drag-and-drop file uploader (PDF, DOCX, XLSX, CSV) with per-file status.
    - Ingested documents list with per-entry Remove buttons.

    Must be called inside ``with st.sidebar:`` from app.py.
    """
    st.header("Documents")

    # Upload widget
    uploaded_files = st.file_uploader(
        "Upload documents",
        type=["pdf", "docx", "xlsx", "csv"],
        accept_multiple_files=True,
        key="doc_uploader",
    )

    # Persist ingested file tracking across reruns
    st.session_state.setdefault("ingested_files", {})

    # Per-file processing
    if uploaded_files:
        for uf in uploaded_files:
            with st.status(f"Processing {uf.name}...") as status:
                suffix = os.path.splitext(uf.name)[1] or ".bin"
                tmp_path = None
                try:
                    with tempfile.NamedTemporaryFile(
                        suffix=suffix, delete=False
                    ) as tmp:
                        tmp.write(uf.read())
                        tmp_path = tmp.name

                    result = ingest(path=tmp_path)

                    if result.status == IngestStatus.SUCCESS:
                        status.update(
                            label=(
                                f"\u2714 {uf.name}"
                                f" \u2014 {result.chunks_stored} chunks indexed"
                            ),
                            state="complete",
                        )
                        st.session_state["ingested_files"][uf.name] = {
                            "doc_id": result.doc_id,
                            "status": result.status.value,
                        }

                    elif result.status == IngestStatus.PARTIAL:
                        status.update(
                            label=(
                                f"\u25d1 {uf.name}"
                                f" \u2014 {result.chunks_stored} chunks indexed"
                                f" (partial)"
                            ),
                            state="complete",
                        )
                        for warning in result.warnings:
                            st.warning(warning)
                        st.session_state["ingested_files"][uf.name] = {
                            "doc_id": result.doc_id,
                            "status": result.status.value,
                        }

                    else:  # FAILURE
                        status.update(
                            label=(
                                f"\u2717 {uf.name}"
                                f" \u2014 {_translate_error(result.error)}"
                            ),
                            state="error",
                        )

                finally:
                    if tmp_path and os.path.exists(tmp_path):
                        os.unlink(tmp_path)

    # -----------------------------------------------------------------------
    # Ingested documents list
    # -----------------------------------------------------------------------
    st.subheader("Indexed Documents")
    docs = list_ingested_documents()
    if not docs:
        st.caption("No documents indexed yet.")
    else:
        for doc in docs:
            col1, col2 = st.columns([4, 1])
            col1.write(
                f"{doc['filename']} ({doc.get('chunks_count', doc.get('total_chunks', '?'))} chunks)"
            )
            if col2.button("Remove", key=f"remove_{doc['doc_id']}"):
                remove_document(doc["doc_id"])
                st.rerun()
