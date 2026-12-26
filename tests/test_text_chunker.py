import pytest

from support_rag.ingestion.text_chunker import chunk_pages


def test_chunk_pages():
    pages = [
        {
            "page_number": 1,
            "text": " ".join(["word"] * 450)
        }
    ]

    chunks = chunk_pages(pages, chunk_size=200, overlap=40)

    assert len(chunks) == 3
    assert chunks[0]["chunk_id"] == 1
    assert chunks[1]["chunk_id"] == 2
    assert chunks[2]["chunk_id"] == 3
    assert all(chunk["page_number"] == 1 for chunk in chunks)


def test_chunk_overlap():
    pages = [
        {
            "page_number": 1,
            "text": " ".join(["word"] * 250)
        }
    ]

    chunks = chunk_pages(pages, chunk_size=200, overlap=40)

    first_chunk_words = chunks[0]["text"].split()
    second_chunk_words = chunks[1]["text"].split()

    assert first_chunk_words[-40:] == second_chunk_words[:40]


def test_empty_page_is_skipped():
    pages = [
        {
            "page_number": 1,
            "text": ""
        }
    ]

    chunks = chunk_pages(pages)

    assert chunks == []


def test_invalid_chunk_size():
    with pytest.raises(ValueError):
        chunk_pages([], chunk_size=0)


def test_invalid_overlap():
    with pytest.raises(ValueError):
        chunk_pages([], chunk_size=200, overlap=200)