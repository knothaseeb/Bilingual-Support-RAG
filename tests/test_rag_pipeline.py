
from support_rag.rag_pipeline import RAGPipeline
from support_rag.ingestion.document_registry import DocumentRegistry
from support_rag.retrieval.embedding_model import EmbeddingModel
from support_rag.retrieval.vector_store import VectorStore


def test_complete_rag_pipeline(tmp_path):
    # Create isolated temporary storage for both databases.
    vector_store = VectorStore(
        storage_path=str(tmp_path / "chroma_db")
    )

    document_registry = DocumentRegistry(
        database_path=tmp_path / "document_registry.db"
    )

    # Initialize the complete RAG pipeline.
    rag_pipeline = RAGPipeline(
        embedding_model=EmbeddingModel(),
        vector_store=vector_store,
        document_registry=document_registry
    )

    # Ingest the sample PDF.
    ingestion_result = rag_pipeline.ingest_pdf(
        "data/sample.pdf"
    )

    print("\nIngestion result:", ingestion_result)

    assert ingestion_result["status"] == "success"
    assert ingestion_result["chunks_created"] > 0

    # Ask a question using the ingested document.
    result = rag_pipeline.ask(
        question="What is the refund period?",
        top_k=1
    )

    print("\nQuestion:", result["question"])
    print("Answer:", result["answer"])
    print("Sources:", result["sources"])
    print("Citation validation:", result["citation_validation"])

    # Verify the generated answer.
    assert "14 days" in result["answer"].lower()
    assert "[source: sample.pdf, page 1]" in result["answer"].lower()

    # Verify retrieved source information.
    assert len(result["sources"]) > 0
    assert result["sources"][0]["page_number"] == 1
    assert result["sources"][0]["source"] == "sample.pdf"

    # Verify citation validation.
    assert result["citation_validation"] is not None
    assert result["citation_validation"]["valid"] is True
    assert result["citation_validation"]["invalid_citations"] == []
