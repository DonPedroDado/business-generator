"""Tests for DASH-02 — upload handler: _translate_error() and ingest loop behavior."""

import pytest


@pytest.mark.skip(reason="DASH-02: upload handler requires Streamlit runtime")
def test_upload_handler_accepts_pdf_and_docx():
    """Verify upload panel ingests PDF/DOCX files via Streamlit file uploader."""
    pass


# ---------------------------------------------------------------------------
# _translate_error() unit tests (7 cases)
# ---------------------------------------------------------------------------

from business_generator.dashboard.sidebar import _translate_error


def test_translate_error_none_returns_unknown():
    """None input returns 'Unknown error'."""
    assert _translate_error(None) == "Unknown error"


def test_translate_error_scanned_keyword():
    """Error containing 'scanned' maps to scanned-image message."""
    result = _translate_error("PDF contains scanned pages")
    assert result == "PDF appears to be a scanned image — text extraction failed. Try a text-based PDF."


def test_translate_error_scanned_case_insensitive():
    """'SCANNED' in uppercase also maps to scanned-image message."""
    result = _translate_error("Document is SCANNED and cannot be parsed")
    assert result == "PDF appears to be a scanned image — text extraction failed. Try a text-based PDF."


def test_translate_error_word_count_keyword():
    """Error containing 'word count' maps to scanned-image message."""
    result = _translate_error("Total word count below threshold")
    assert result == "PDF appears to be a scanned image — text extraction failed. Try a text-based PDF."


def test_translate_error_unsupported_file_type():
    """Error containing 'unsupported file type' maps to supported-formats message."""
    result = _translate_error("Unsupported file type: .pptx")
    assert result == "File type not supported. Use PDF, DOCX, XLSX, or CSV."


def test_translate_error_permission():
    """Error containing 'permission' maps to file-permission message."""
    result = _translate_error("PermissionError: cannot read file")
    assert result == "Could not read the file — check file permissions."


def test_translate_error_unrecognized_returns_raw():
    """Unrecognized error string is returned unchanged."""
    raw = "Some exotic parser failure occurred"
    assert _translate_error(raw) == raw


def test_translate_error_empty_string_returns_empty():
    """Empty string is returned unchanged (not 'Unknown error')."""
    assert _translate_error("") == ""
