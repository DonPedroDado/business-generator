"""Wave 0 test stub for DASH-02 — upload handler tests require Streamlit runtime."""

import pytest


@pytest.mark.skip(reason="DASH-02: upload handler requires Streamlit runtime")
def test_upload_handler_accepts_pdf_and_docx():
    """Verify upload panel ingests PDF/DOCX files via Streamlit file uploader."""
    pass
