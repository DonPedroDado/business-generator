import fitz  # PyMuPDF — already a dep via pymupdf4llm
from business_generator.ingestion.parsers.pdf import ingest_pdf
from business_generator.ingestion.pipeline import IngestStatus


def test_digital_pdf_ingestion(sample_pdf_path):
    result = ingest_pdf(sample_pdf_path, "annual_report.pdf")
    assert result.status == IngestStatus.SUCCESS
    assert result.chunks_stored > 0
    assert result.error is None
    assert result.filename == "annual_report.pdf"


def test_scanned_pdf_detection(scanned_pdf_path):
    result = ingest_pdf(scanned_pdf_path, "scanned.pdf")
    assert result.status == IngestStatus.FAILURE
    assert "scanned image" in result.error
    assert "OCR" in result.error
    assert result.chunks_stored == 0


def test_partial_pdf_warnings(tmp_path):
    """PDF where some pages have content and some are blank — PARTIAL, not FAILURE."""
    doc = fitz.open()
    # Page 0: good content — use insert_textbox so text wraps within the page
    p = doc.new_page()
    p.insert_textbox(fitz.Rect(50, 50, 545, 750), "Strategic analysis of market position. " * 25)
    # Page 1: blank (simulates failed parse)
    doc.new_page()
    # Page 2: good content
    p2 = doc.new_page()
    p2.insert_textbox(fitz.Rect(50, 50, 545, 750), "Revenue breakdown by segment. " * 25)
    pdf_path = tmp_path / "partial.pdf"
    doc.save(str(pdf_path))
    doc.close()

    result = ingest_pdf(pdf_path, "partial.pdf")
    assert result.status == IngestStatus.PARTIAL
    assert result.chunks_stored > 0
    assert len(result.warnings) > 0
    assert result.error is None
