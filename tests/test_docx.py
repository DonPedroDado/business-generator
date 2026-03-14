import pytest
from docx import Document
from unittest.mock import patch
from business_generator.ingestion.parsers.docx import ingest_docx
from business_generator.ingestion.pipeline import IngestStatus


@pytest.fixture
def mock_collection(tmp_chroma_client):
    """Isolated ChromaDB collection injected into parsers for test isolation."""
    col = tmp_chroma_client.get_or_create_collection(
        name="test_docx",
        metadata={"hnsw:space": "cosine"},
    )
    return col


@pytest.fixture
def sample_docx(tmp_path):
    doc = Document()
    doc.add_heading("Annual Market Analysis Report", 0)
    doc.add_paragraph(
        "This report provides a comprehensive analysis of market trends for fiscal year 2025. "
        "Revenue growth was observed across all major segments. The technology sector led "
        "performance with 18% year-over-year growth. Consumer goods followed with 11% growth."
        "      Strategic investments in emerging markets contributed significantly to results."
    )
    doc.add_paragraph(
        "Regional breakdown: North America showed the strongest performance. Europe maintained "
        "steady growth despite macro headwinds. Asia Pacific expanded rapidly. Latin America "
        "saw mixed results with Mexico outperforming Brazil in revenue contribution this year."
    )
    # Add a table
    table = doc.add_table(rows=4, cols=3)
    table.cell(0, 0).text = "Region"
    table.cell(0, 1).text = "Revenue"
    table.cell(0, 2).text = "Growth"
    table.cell(1, 0).text = "North America"
    table.cell(1, 1).text = "$1.2B"
    table.cell(1, 2).text = "15%"
    table.cell(2, 0).text = "Europe"
    table.cell(2, 1).text = "$0.8B"
    table.cell(2, 2).text = "9%"
    table.cell(3, 0).text = "Asia Pacific"
    table.cell(3, 1).text = "$0.6B"
    table.cell(3, 2).text = "22%"

    p = tmp_path / "market_report.docx"
    doc.save(str(p))
    return p


def test_docx_paragraphs_and_tables(sample_docx, mock_collection):
    with patch(
        "business_generator.ingestion.parsers.docx.get_or_create_internal_docs_collection",
        return_value=mock_collection,
    ):
        result = ingest_docx(sample_docx, "market_report.docx")

    assert result.status == IngestStatus.SUCCESS
    assert result.chunks_stored > 0
    assert result.error is None

    # Verify table content is preserved — not lost
    stored = mock_collection.get(where={"doc_id": result.doc_id}, include=["documents"])
    all_text = " ".join(stored["documents"])

    # Table rows must appear in stored content
    assert "North America" in all_text, "Table content not found in stored chunks"
    assert "Revenue" in all_text, "Table header not found in stored chunks"

    # Paragraph content must appear too
    assert "market trends" in all_text.lower(), "Paragraph content not found in stored chunks"
