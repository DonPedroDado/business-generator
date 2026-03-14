import csv
import pytest
import openpyxl
from unittest.mock import patch
from business_generator.ingestion.parsers.spreadsheet import ingest_xlsx, ingest_csv
from business_generator.ingestion.pipeline import IngestStatus


@pytest.fixture
def mock_collection(tmp_chroma_client):
    """Isolated ChromaDB collection injected into parsers for test isolation."""
    import chromadb
    col = tmp_chroma_client.get_or_create_collection(
        name="test_spreadsheet",
        metadata={"hnsw:space": "cosine"},
    )
    return col


@pytest.fixture
def sample_xlsx(tmp_path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Company", "Revenue", "Year", "Market", "Growth", "Segment"])
    ws.append(["Acme Corp", "1000000", "2024", "North America", "12%", "Enterprise"])
    ws.append(["Beta Inc", "500000", "2024", "Europe", "8%", "SMB"])
    ws.append(["Gamma Ltd", "750000", "2024", "Asia Pacific", "15%", "Enterprise"])
    p = tmp_path / "financials.xlsx"
    wb.save(p)
    return p


@pytest.fixture
def sample_csv(tmp_path):
    p = tmp_path / "market_data.csv"
    with open(p, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Ticker", "Price", "Volume", "Sector", "PE_Ratio"])
        writer.writerow(["AAPL", "175.00", "50000000", "Technology", "28.5"])
        writer.writerow(["GOOGL", "140.00", "25000000", "Technology", "22.1"])
        writer.writerow(["JPM", "195.00", "15000000", "Finance", "11.2"])
    return p


def test_xlsx_header_prepend(sample_xlsx, mock_collection):
    """Each XLSX chunk must contain the header row for column context."""
    with patch(
        "business_generator.ingestion.parsers.spreadsheet.get_or_create_internal_docs_collection",
        return_value=mock_collection,
    ):
        result = ingest_xlsx(sample_xlsx, "financials.xlsx")

    assert result.status == IngestStatus.SUCCESS
    assert result.chunks_stored == 3   # 3 data rows

    stored = mock_collection.get(where={"doc_id": result.doc_id}, include=["documents"])
    for doc in stored["documents"]:
        assert "HEADERS:" in doc, f"Chunk missing HEADERS line: {doc[:100]}"
        assert "Company" in doc, f"Chunk missing column 'Company': {doc[:100]}"
        assert "Revenue" in doc, f"Chunk missing column 'Revenue': {doc[:100]}"


def test_csv_row_chunking(sample_csv, mock_collection):
    """Each CSV row becomes exactly one chunk with headers prepended."""
    with patch(
        "business_generator.ingestion.parsers.spreadsheet.get_or_create_internal_docs_collection",
        return_value=mock_collection,
    ):
        result = ingest_csv(sample_csv, "market_data.csv")

    assert result.status == IngestStatus.SUCCESS
    assert result.chunks_stored == 3   # 3 data rows

    stored = mock_collection.get(where={"doc_id": result.doc_id}, include=["documents"])
    for doc in stored["documents"]:
        assert "HEADERS:" in doc
        assert "Ticker" in doc
        assert "ROW:" in doc
