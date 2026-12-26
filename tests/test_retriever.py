
import numpy as np
import pytest

from support_rag.retrieval.retriever import Retriever
from support_rag.retrieval.embedding_model import EmbeddingModel
from support_rag.retrieval.vector_store import VectorStore
from support_rag.ingestion.document_loader import extract_text_from_pdf
from support_rag.ingestion.text_chunker import chunk_pages


def test_retrieve_relevant_chunks(tmp_path):
    # Prepare sample documents
    pages = extract_text_from_pdf("data/sample.pdf")
    chunks = chunk_pages(pages)

    # Generate embeddings
    embedding_model = EmbeddingModel()
    document_texts = [chunk["text"] for chunk in chunks]
    document_embeddings = embedding_model.embed_documents(document_texts)

    # Store documents in a temporary database
    vector_store = VectorStore(
        storage_path=str(tmp_path / "chroma_db")
    )
    vector_store.add_documents(chunks, document_embeddings)

    # Create retriever
    retriever = Retriever(
        embedding_model=embedding_model,
        vector_store=vector_store
    )

    # Retrieve relevant chunks
    results = retriever.retrieve(
        "What is the refund period?",
        top_k=1
    )

    assert len(results) == 1
    assert "14 days" in results[0]["text"]
    assert results[0]["page_number"] == 1
    assert isinstance(results[0]["distance"], float)


def test_retrieve_empty_query():
    retriever = Retriever.__new__(Retriever)

    with pytest.raises(ValueError):
        retriever.retrieve("   ")


def test_retrieve_invalid_top_k():
    retriever = Retriever.__new__(Retriever)

    with pytest.raises(ValueError):
        retriever.retrieve("What is the refund period?", top_k=0)
