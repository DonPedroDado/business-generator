import csv
import pytest
import fitz  # PyMuPDF
import openpyxl
from docx import Document
from business_generator.ingestion.manager import ingest, list_ingested_documents, remove_document
from business_generator.ingestion.pipeline import IngestStatus


@pytest.fixture(autouse=True)
def clean_collection():
    """Remove all documents from collection before each test to avoid cross-test pollution."""
    # Get all doc_ids and remove them
    docs = list_ingested_documents()
    for doc in docs:
        remove_document(doc["doc_id"])
    yield
    # Cleanup after test too
    docs = list_ingested_documents()
    for doc in docs:
        remove_document(doc["doc_id"])


@pytest.fixture
def sample_pdf(tmp_path):
    doc = fitz.open()
    page = doc.new_page()
    rect = fitz.Rect(50, 50, 500, 700)
    page.insert_textbox(rect, "Annual Revenue Analysis Report\n" + "Market performance data. " * 30)
    p = tmp_path / "report.pdf"
    doc.save(str(p))
    doc.close()
    return p


@pytest.fixture
def sample_xlsx(tmp_path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Company", "Revenue", "Year", "Market", "Growth", "Region"])
    ws.append(["Acme Corp", "1000000", "2024", "North America", "12%", "US"])
    ws.append(["Beta Inc", "500000", "2024", "Europe", "8%", "UK"])
    p = tmp_path / "data.xlsx"
    wb.save(p)
    return p


@pytest.fixture
def sample_csv(tmp_path):
    p = tmp_path / "signals.csv"
    with open(p, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Ticker", "Price", "Volume", "Sector", "PE_Ratio"])
        writer.writerow(["AAPL", "175.00", "50000000", "Technology", "28.5"])
        writer.writerow(["MSFT", "420.00", "35000000", "Technology", "35.2"])
    return p


@pytest.fixture
def sample_docx(tmp_path):
    doc = Document()
    doc.add_paragraph("Strategic market analysis for Q4 2025. " * 20)
    table = doc.add_table(rows=2, cols=3)
    table.cell(0, 0).text = "Metric"
    table.cell(0, 1).text = "Value"
    table.cell(0, 2).text = "Change"
    table.cell(1, 0).text = "Revenue"
    table.cell(1, 1).text = "$5.2B"
    table.cell(1, 2).text = "+12%"
    p = tmp_path / "strategy.docx"
    doc.save(str(p))
    return p


def test_list_documents_empty():
    assert list_ingested_documents() == []


def test_ingest_pdf_and_list(sample_pdf):
    result = ingest(path=sample_pdf)
    assert result.status == IngestStatus.SUCCESS
    assert result.chunks_stored > 0

    docs = list_ingested_documents()
    assert len(docs) == 1
    assert docs[0]["filename"] == "report.pdf"
    assert docs[0]["source_type"] == "pdf"
    assert docs[0]["doc_id"] == result.doc_id


def test_ingest_xlsx_and_list(sample_xlsx):
    result = ingest(path=sample_xlsx)
    assert result.status == IngestStatus.SUCCESS

    docs = list_ingested_documents()
    assert any(d["source_type"] == "xlsx" for d in docs)


def test_ingest_csv_and_list(sample_csv):
    result = ingest(path=sample_csv)
    assert result.status == IngestStatus.SUCCESS

    docs = list_ingested_documents()
    assert any(d["source_type"] == "csv" for d in docs)


def test_ingest_docx_and_list(sample_docx):
    result = ingest(path=sample_docx)
    assert result.status == IngestStatus.SUCCESS

    docs = list_ingested_documents()
    assert any(d["source_type"] == "docx" for d in docs)


def test_remove_document(sample_pdf):
    result = ingest(path=sample_pdf)
    assert result.chunks_stored > 0

    docs_before = list_ingested_documents()
    assert len(docs_before) == 1

    removed = remove_document(result.doc_id)
    assert removed > 0

    docs_after = list_ingested_documents()
    assert len(docs_after) == 0


def test_remove_nonexistent_document_returns_zero():
    from business_generator.ingestion.duplicate import compute_doc_id
    fake_id = compute_doc_id(b"nonexistent content xyz")
    count = remove_document(fake_id)
    assert count == 0  # Must not raise


def test_ingest_unsupported_extension(tmp_path):
    unsupported = tmp_path / "data.pptx"
    unsupported.write_bytes(b"fake content")
    result = ingest(path=unsupported)
    assert result.status == IngestStatus.FAILURE
    assert "Unsupported file type" in result.error


def test_ingest_multiple_docs_list_all(sample_pdf, sample_xlsx):
    ingest(path=sample_pdf)
    ingest(path=sample_xlsx)

    docs = list_ingested_documents()
    assert len(docs) == 2
    types = {d["source_type"] for d in docs}
    assert "pdf" in types
    assert "xlsx" in types


def test_ingest_url_via_path_string():
    """ingest() accepts URL as string path argument (convenience routing)."""
    from unittest.mock import patch, AsyncMock
    from business_generator.ingestion.pipeline import IngestStatus as IS

    mock_pages = [{"url": "https://example.com", "markdown": "Company overview content here. " * 20}]
    with patch("business_generator.ingestion.parsers.web._crawl", new_callable=AsyncMock) as mock_crawl:
        mock_crawl.return_value = (mock_pages, None)
        result = ingest(path="https://example.com")

    assert result.status == IS.SUCCESS
    assert result.chunks_stored > 0
