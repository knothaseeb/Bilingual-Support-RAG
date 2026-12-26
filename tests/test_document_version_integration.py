
from pathlib import Path

import pytest

from support_rag.rag_pipeline import RAGPipeline
from support_rag.ingestion.document_registry import DocumentRegistry
from support_rag.retrieval.vector_store import VectorStore


class MockEmbeddingModel:
    def embed_documents(self, texts):
        return [[0.1, 0.2, 0.3] for _ in texts]

    def embed_query(self, query):
        return [0.1, 0.2, 0.3]


class FailingCleanupVectorStore(VectorStore):
    def delete_document_version(self, document_id, version):
        if version == 1:
            raise RuntimeError("Simulated old-version cleanup failure.")

        return super().delete_document_version(
            document_id,
            version
        )


class FailingDocumentDeletionVectorStore(VectorStore):
    def __init__(self, storage_path):
        super().__init__(storage_path)
        self.fail_delete = False

    def delete_document(self, document_id):
        if self.fail_delete:
            raise RuntimeError("Simulated ChromaDB deletion failure.")

        return super().delete_document(document_id)


class MockAnswerGenerator:
    def generate_answer(self, question, retrieved_chunks):
        return "Refunds are available within 30 days."


class MockAnswerabilityChecker:
    def check_answerability(self, question, retrieved_chunks):
        return {
            "status": "supported",
            "explanation": "The retrieved policy supports the answer."
        }


class MockCitationValidator:
    def validate(self, answer, retrieved_chunks):
        return {
            "valid": True,
            "reason": "Mock citation validation.",
            "invalid_citations": []
        }


def extract_mock_pdf_text(monkeypatch):
    def extract_text(pdf_path):
        content = Path(pdf_path).read_bytes().decode("utf-8")

        return [
            {
                "page_number": 1,
                "text": content
            }
        ]

    monkeypatch.setattr(
        "support_rag.rag_pipeline.extract_text_from_pdf",
        extract_text
    )


def create_pipeline(tmp_path, vector_store=None):
    if vector_store is None:
        vector_store = VectorStore(
            storage_path=str(tmp_path / "chroma_db")
        )

    document_registry = DocumentRegistry(
        database_path=tmp_path / "document_registry.db"
    )

    pipeline = RAGPipeline(
        embedding_model=MockEmbeddingModel(),
        vector_store=vector_store,
        document_registry=document_registry,
        answer_generator=MockAnswerGenerator(),
        answerability_checker=MockAnswerabilityChecker(),
        citation_validator=MockCitationValidator()
    )

    return pipeline, vector_store, document_registry


def test_real_chroma_retrieves_only_active_document_version(
    tmp_path,
    monkeypatch
):
    extract_mock_pdf_text(monkeypatch)

    vector_store = FailingCleanupVectorStore(
        storage_path=str(tmp_path / "chroma_db")
    )

    pipeline, vector_store, document_registry = create_pipeline(
        tmp_path,
        vector_store=vector_store
    )

    pdf_path = tmp_path / "refund_policy.pdf"

    # Ingest version 1.
    pdf_path.write_bytes(
        b"Refunds are available within 14 days."
    )

    first_result = pipeline.ingest_pdf(pdf_path)

    assert first_result["status"] == "success"
    assert first_result["version"] == 1

    # Update the policy to version 2.
    pdf_path.write_bytes(
        b"Refunds are available within 30 days."
    )

    second_result = pipeline.ingest_pdf(pdf_path)

    assert second_result["status"] == "success_cleanup_pending"
    assert second_result["version"] == 2

    # Verify that both versions physically remain in ChromaDB.
    stored_chunks = vector_store.get_document_chunks(
        first_result["document_id"]
    )

    stored_versions = {
        metadata["version"]
        for metadata in stored_chunks["metadatas"]
    }

    assert stored_versions == {1, 2}

    # Ask a question through the real retrieval pipeline.
    result = pipeline.ask(
        question="What is the refund period?",
        top_k=5
    )

    # Only the active version should be retrieved.
    assert len(result["sources"]) == 1

    assert result["sources"][0]["text"] == (
        "Refunds are available within 30 days."
    )

    assert result["sources"][0]["source"] == "refund_policy.pdf"

    assert result["answer"] == (
        "Refunds are available within 30 days."
    )

    # Confirm that the registry identifies version 2 as current.
    active_versions = document_registry.get_active_document_versions()

    assert active_versions == {
        first_result["document_id"]: 2
    }


def test_real_chroma_deletes_all_document_versions(
    tmp_path,
    monkeypatch
):
    extract_mock_pdf_text(monkeypatch)

    vector_store = FailingCleanupVectorStore(
        storage_path=str(tmp_path / "chroma_db")
    )

    pipeline, vector_store, document_registry = create_pipeline(
        tmp_path,
        vector_store=vector_store
    )

    pdf_path = tmp_path / "refund_policy.pdf"

    # Ingest version 1.
    pdf_path.write_bytes(
        b"Refunds are available within 14 days."
    )

    first_result = pipeline.ingest_pdf(pdf_path)

    # Update to version 2 while intentionally leaving version 1.
    pdf_path.write_bytes(
        b"Refunds are available within 30 days."
    )

    second_result = pipeline.ingest_pdf(pdf_path)

    assert second_result["status"] == "success_cleanup_pending"

    document_id = first_result["document_id"]

    # Confirm both versions exist before deletion.
    stored_chunks = vector_store.get_document_chunks(document_id)

    assert {
        metadata["version"]
        for metadata in stored_chunks["metadatas"]
    } == {1, 2}

    # Delete the entire document.
    deletion_result = pipeline.delete_document(document_id)

    assert deletion_result["status"] == "deleted"
    assert deletion_result["chunks_deleted"] == len(
        stored_chunks["ids"]
    )

    # Verify that ChromaDB contains no remaining document chunks.
    remaining_chunks = vector_store.get_document_chunks(document_id)

    assert remaining_chunks["ids"] == []

    # Verify that SQLite no longer considers it active or pending.
    assert document_registry.get_active_document_versions() == {}
    assert document_registry.get_pending_deletions() == []


def test_real_chroma_deletion_failure_is_safe_and_retryable(
    tmp_path,
    monkeypatch
):
    extract_mock_pdf_text(monkeypatch)

    vector_store = FailingDocumentDeletionVectorStore(
        storage_path=str(tmp_path / "chroma_db")
    )

    pipeline, vector_store, document_registry = create_pipeline(
        tmp_path,
        vector_store=vector_store
    )

    pdf_path = tmp_path / "refund_policy.pdf"

    # Ingest the document.
    pdf_path.write_bytes(
        b"Refunds are available within 14 days."
    )

    ingestion_result = pipeline.ingest_pdf(pdf_path)

    document_id = ingestion_result["document_id"]

    stored_before_deletion = vector_store.get_document_chunks(
        document_id
    )

    assert len(stored_before_deletion["ids"]) > 0

    # Simulate a ChromaDB deletion failure.
    vector_store.fail_delete = True

    failed_result = pipeline.delete_document(document_id)

    assert failed_result["status"] == "deletion_pending"

    # The vectors remain physically stored.
    stored_after_failure = vector_store.get_document_chunks(
        document_id
    )

    assert len(stored_after_failure["ids"]) == len(
        stored_before_deletion["ids"]
    )

    # The document must no longer be active.
    assert document_registry.get_active_document_versions() == {}

    assert document_registry.get_pending_deletions() == [
        {
            "document_id": document_id,
            "filename": "refund_policy.pdf",
            "version": 1
        }
    ]

    # Retrieval must not return the pending-deletion document.
    result = pipeline.retriever.retrieve(
        query="What is the refund period?",
        top_k=5
    )

    assert result == []

    # Resolve the simulated failure and retry deletion.
    vector_store.fail_delete = False

    retry_result = pipeline.delete_document(document_id)

    assert retry_result["status"] == "deleted"

    # Verify that ChromaDB is now empty for this document.
    remaining_chunks = vector_store.get_document_chunks(document_id)

    assert remaining_chunks["ids"] == []

    assert document_registry.get_active_document_versions() == {}
    assert document_registry.get_pending_deletions() == []
