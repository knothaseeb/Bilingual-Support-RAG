import pytest
import pymupdf

from support_rag.ingestion.document_loader import extract_text_from_pdf


def test_extract_text_from_pdf_file_not_found():
    with pytest.raises(FileNotFoundError):
        extract_text_from_pdf("nonexistent.pdf")


def test_extract_text_from_pdf():
    pages = extract_text_from_pdf("data/sample.pdf")

    assert len(pages) == 1
    assert pages[0]["page_number"] == 1
    assert "Bilingual Support RAG" in pages[0]["text"]
    assert "9 AM to 5 PM" in pages[0]["text"]
    assert "14 days" in pages[0]["text"]


def test_extract_text_from_non_pdf_file():
    with pytest.raises(ValueError):
        extract_text_from_pdf("README.md")


def test_extract_text_from_corrupted_pdf(tmp_path):
    corrupted_pdf = tmp_path / "corrupted.pdf"
    corrupted_pdf.write_text("This is not a valid PDF file.")

    with pytest.raises(pymupdf.FileDataError):
        extract_text_from_pdf(corrupted_pdf)