"""Sidebar UI for the Business Generator dashboard.

Provides:
    render_docs_section()     -- document upload + file list UI
    _translate_error()        -- human-readable error mapping for ingest failures
    render_identity_section() -- company identity display, inline edit, and re-pin
    _identity_fields_from_session() -- assemble CompanyIdentity from session_state
    render_history_section()  -- Past Analyses collapsible list with View/Re-run/Delete
"""

from __future__ import annotations

import json
import os
import tempfile

import streamlit as st

from business_generator.dashboard.history_db import list_analyses, get_analysis, delete_analysis
from business_generator.identity.store import get_active, approve_identity
from business_generator.identity.manager import generate_identity, compute_diff
from business_generator.identity.pipeline import IdentityStatus
from business_generator.identity.models import CompanyIdentity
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
    # URL crawl block
    # -----------------------------------------------------------------------
    st.subheader("Crawl a URL")
    col1, col2 = st.columns([4, 1])
    typed_url = col1.text_input("URL", key="url_input", label_visibility="collapsed")
    is_crawling = st.session_state.get("url_crawling", False)
    crawl_clicked = col2.button(
        "Crawl",
        key="url_crawl_btn",
        disabled=(not typed_url.strip()) or is_crawling,
    )

    if typed_url.strip() and not (
        typed_url.startswith("http://") or typed_url.startswith("https://")
    ):
        st.warning("URL must start with http:// or https://")
    elif crawl_clicked and typed_url.strip() and not is_crawling:
        st.session_state["url_crawling"] = True
        with st.status("Crawling URL...") as status:
            result = ingest(url=typed_url.strip())
            if result.status == IngestStatus.SUCCESS:
                status.update(
                    label=f"\u2714 {result.chunks_stored} chunks indexed",
                    state="complete",
                )
                st.session_state["url_input"] = ""
            else:
                status.update(
                    label=f"\u2717 {_translate_error(result.error)}",
                    state="error",
                )
        st.session_state["url_crawling"] = False
        if result.status == IngestStatus.SUCCESS:
            st.rerun()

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


# ---------------------------------------------------------------------------
# Company Identity section
# ---------------------------------------------------------------------------


def _identity_fields_from_session(session_state: dict) -> CompanyIdentity:
    """Assemble a CompanyIdentity from session_state edit keys (ie_*).

    List-type fields are stored as newline-separated strings in text_area
    widgets; this function splits them back into lists, stripping blank entries.

    Args:
        session_state: A dict-like object containing ``ie_*`` edit keys and
            ``_ie_orig_identity`` (the original CompanyIdentity, used to
            preserve any fields not exposed in the edit form).

    Returns:
        A new CompanyIdentity built from the session_state values.
    """

    def _parse_list(raw: str) -> list[str]:
        return [item.strip() for item in raw.splitlines() if item.strip()]

    return CompanyIdentity(
        company_name=session_state.get("ie_company_name", ""),
        industry=session_state.get("ie_industry", ""),
        core_products=_parse_list(session_state.get("ie_core_products", "")),
        differentiators=_parse_list(session_state.get("ie_differentiators", "")),
        strategic_priorities=_parse_list(session_state.get("ie_strategic_priorities", "")),
        additional_context=session_state.get("ie_additional_context") or None,
    )


def render_identity_section() -> None:
    """Render the Company Identity section in the Streamlit sidebar.

    Provides:
    - Display mode: shows company_name, industry, and a caption with
      additional_context (truncated to 200 chars).
    - Edit mode: inline text_input/text_area widgets for all fields; list
      fields use one item per line convention.
    - Two-step re-pin confirmation: clicking Save & Re-pin sets
      ``identity_pending_save`` flag; clicking Confirm Re-pin calls
      ``approve_identity()`` and resets to display mode.

    Must be called inside ``with st.sidebar:`` from app.py.
    """
    st.header("Company Identity")
    identity = get_active()

    # When identity_edit_mode is True (set after generation or Edit Identity click),
    # jump directly to edit mode — even if get_active() still returns None.
    if st.session_state.get("identity_edit_mode", False):
        pass  # fall through to the else branch below

    elif identity is None:
        # Guard: require at least one indexed document
        has_docs = len(list_ingested_documents()) > 0
        is_generating = st.session_state.get("identity_generating", False)

        clicked = st.button(
            "Generate Identity",
            key="identity_generate_btn",
            disabled=(not has_docs) or is_generating,
            help="Upload documents first" if not has_docs else None,
        )

        if clicked and not is_generating:
            st.session_state["identity_generating"] = True
            with st.status("Generating company identity...") as status:
                result = generate_identity()
                if result.status == IdentityStatus.SUCCESS:
                    # Pre-populate edit fields from generated draft
                    st.session_state["ie_company_name"]          = result.identity.company_name
                    st.session_state["ie_industry"]              = result.identity.industry
                    st.session_state["ie_core_products"]         = "\n".join(result.identity.core_products)
                    st.session_state["ie_differentiators"]       = "\n".join(result.identity.differentiators)
                    st.session_state["ie_strategic_priorities"]  = "\n".join(result.identity.strategic_priorities)
                    st.session_state["ie_additional_context"]    = result.identity.additional_context or ""
                    st.session_state["_ie_source_chunks"]        = result.source_chunks
                    st.session_state["_ie_is_first_pin"]         = True
                    st.session_state["_ie_generation_diff"]      = ""   # no old identity to diff
                    st.session_state["identity_edit_mode"]       = True
                    st.session_state["identity_generating"]      = False
                    status.update(label="\u2714 Identity generated", state="complete")
                else:
                    st.session_state["identity_generating"] = False
                    status.update(
                        label=f"\u2717 Generation failed: {result.error}",
                        state="error",
                    )
            # Rerun only on success, after status.update() has completed
            if st.session_state.get("identity_edit_mode"):
                st.rerun()
        return

    if not st.session_state.get("identity_edit_mode", False):
        # --- DISPLAY MODE ---
        st.markdown(f"**{identity.company_name}** — {identity.industry}")
        if identity.additional_context:
            caption_text = (
                identity.additional_context[:200] + "..."
                if len(identity.additional_context) > 200
                else identity.additional_context
            )
            st.caption(caption_text)
        if st.button("Edit Identity", key="identity_edit_btn"):
            # Pre-populate session_state edit fields from current identity
            st.session_state["ie_company_name"] = identity.company_name
            st.session_state["ie_industry"] = identity.industry
            st.session_state["ie_core_products"] = "\n".join(identity.core_products)
            st.session_state["ie_differentiators"] = "\n".join(identity.differentiators)
            st.session_state["ie_strategic_priorities"] = "\n".join(
                identity.strategic_priorities
            )
            st.session_state["ie_additional_context"] = identity.additional_context or ""
            st.session_state["_ie_orig_identity"] = identity
            st.session_state["identity_edit_mode"] = True
            st.rerun()

    else:
        # --- EDIT MODE ---
        # AI-generated draft caption (shown when coming from generation flow)
        if st.session_state.get("_ie_is_first_pin") or st.session_state.get("_ie_generation_diff") is not None:
            st.caption("AI-generated draft. Review all fields before pinning.")

        # Diff expander for re-gen case (not shown for first-time users)
        generation_diff = st.session_state.get("_ie_generation_diff")
        if generation_diff is not None and not st.session_state.get("_ie_is_first_pin", False):
            with st.expander("View changes (old \u2192 new)", expanded=False):
                if generation_diff:
                    st.code(generation_diff)
                else:
                    st.info("No changes from prior version")

        st.caption("Edit fields below. One item per line for list fields.")
        company_name = st.text_input("Company Name", key="ie_company_name")
        industry = st.text_input("Industry", key="ie_industry")
        core_products = st.text_area(
            "Core Products (one per line)", key="ie_core_products"
        )
        differentiators = st.text_area(
            "Differentiators (one per line)", key="ie_differentiators"
        )
        strategic_priorities = st.text_area(
            "Strategic Priorities (one per line)", key="ie_strategic_priorities"
        )
        additional_context = st.text_area(
            "Additional Context", key="ie_additional_context", height=100
        )

        # Context-sensitive button labels
        is_first = st.session_state.get("_ie_is_first_pin", False)
        save_label    = "Approve & Pin" if is_first else "Save & Re-pin"
        confirm_label = "Confirm Pin"   if is_first else "Confirm Re-pin"

        col1, col2 = st.columns(2)
        if col1.button(save_label, key="identity_save_btn"):
            st.session_state["identity_pending_save"] = True

        # Two-step confirmation
        if st.session_state.get("identity_pending_save", False):
            st.warning(
                "Pinning this identity. All future analyses will use this summary."
                " Confirm?" if is_first else
                "Re-pinning this identity. All future analyses will use the updated"
                " summary. Confirm re-pin?"
            )
            if st.button(confirm_label, key="identity_confirm_btn"):
                new_identity = CompanyIdentity(
                    company_name=company_name,
                    industry=industry,
                    core_products=[
                        p.strip() for p in core_products.splitlines() if p.strip()
                    ],
                    differentiators=[
                        d.strip() for d in differentiators.splitlines() if d.strip()
                    ],
                    strategic_priorities=[
                        s.strip()
                        for s in strategic_priorities.splitlines()
                        if s.strip()
                    ],
                    additional_context=additional_context or None,
                )
                source_chunks = st.session_state.pop("_ie_source_chunks", None)
                approve_identity(new_identity, source_chunks)
                st.session_state.pop("_ie_is_first_pin", None)
                st.session_state.pop("_ie_generation_diff", None)
                st.session_state["identity_edit_mode"] = False
                st.session_state["identity_pending_save"] = False
                st.success("Identity re-pinned successfully.")
                st.rerun()

        if col2.button("Cancel", key="identity_cancel_btn"):
            st.session_state["identity_edit_mode"] = False
            st.session_state["identity_pending_save"] = False
            st.session_state.pop("_ie_is_first_pin", None)
            st.session_state.pop("_ie_generation_diff", None)
            st.session_state.pop("_ie_source_chunks", None)
            st.session_state.pop("identity_generating", None)
            st.rerun()


# ---------------------------------------------------------------------------
# Analysis history section
# ---------------------------------------------------------------------------


def render_history_section() -> None:
    """Render the Past Analyses section in the Streamlit sidebar.

    Provides a collapsible list of completed analyses with View, Re-run, and
    Delete actions. Loaded from SQLite via history_db.

    Must be called inside ``with st.sidebar:`` from app.py.
    """
    with st.expander("Past Analyses", expanded=False):
        entries = list_analyses(limit=50)
        if not entries:
            st.caption("No analyses yet.")
            return
        for entry in entries:
            question_truncated = (
                entry["question"][:60] + "..."
                if len(entry["question"]) > 60
                else entry["question"]
            )
            date_str = entry["created_at"][:10]  # ISO date portion
            blend_pct = int(entry["blend_ratio"] * 100)
            label = f"{question_truncated} · {date_str} · {blend_pct}% market"
            st.caption(label)
            col1, col2, col3 = st.columns(3)
            if col1.button("View", key=f"hist_view_{entry['id']}"):
                full = get_analysis(entry["id"])
                if full:
                    st.session_state["last_result"] = json.loads(full["result_json"])
                    st.session_state["blend_ratio"] = int(entry["blend_ratio"] * 100)
                    st.session_state["loaded_history_id"] = entry["id"]
                    st.rerun()
            if col2.button("Re-run", key=f"hist_rerun_{entry['id']}"):
                full = get_analysis(entry["id"])
                if full:
                    st.session_state["question_input"] = full["question"]
                    st.session_state["blend_ratio"] = int(entry["blend_ratio"] * 100)
                    st.rerun()
            if col3.button("Delete", key=f"hist_del_{entry['id']}"):
                delete_analysis(entry["id"])
                st.rerun()
            st.divider()
