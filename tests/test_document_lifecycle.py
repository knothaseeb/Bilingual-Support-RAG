
from pathlib import Path

import pytest

from support_rag.rag_pipeline import RAGPipeline
from support_rag.ingestion.document_registry import DocumentRegistry


class MockEmbeddingModel:
    def embed_documents(self, texts):
        return [[0.1, 0.2, 0.3] for _ in texts]

    def embed_query(self, query):
        return [0.1, 0.2, 0.3]


class MockVectorStore:
    def __init__(self):
        self.documents = {}
        self.fail_add = False
        self.fail_delete = False
        self.add_calls = 0
        self.last_active_document_versions = None

    def add_documents(self, chunks, embeddings):
        self.add_calls += 1

        if self.fail_add:
            raise RuntimeError("Simulated vector storage failure.")

        for chunk in chunks:
            key = (
                chunk["document_id"],
                chunk["version"],
                chunk["chunk_id"]
            )
            self.documents[key] = chunk

    def delete_document_version(self, document_id, version):
        if self.fail_delete:
            raise RuntimeError("Simulated vector cleanup failure.")

        keys_to_delete = [
            key
            for key in self.documents
            if key[0] == document_id and key[1] == version
        ]

        for key in keys_to_delete:
            del self.documents[key]

        return {
            "document_id": document_id,
            "version": version,
            "chunks_deleted": len(keys_to_delete),
            "status": "deleted"
        }

    def delete_document(self, document_id):
        if self.fail_delete:
            raise RuntimeError("Simulated document deletion failure.")

        keys_to_delete = [
            key
            for key in self.documents
            if key[0] == document_id
        ]

        for key in keys_to_delete:
            del self.documents[key]

        return {
            "document_id": document_id,
            "chunks_deleted": len(keys_to_delete),
            "status": "deleted"
        }

    def search(
        self,
        query_embedding,
        top_k=3,
        active_document_versions=None
    ):
        self.last_active_document_versions = active_document_versions

        matching_chunks = []

        for chunk in self.documents.values():
            if active_document_versions is not None:
                active_version = active_document_versions.get(
                    chunk["document_id"]
                )

                if active_version != chunk["version"]:
                    continue

            matching_chunks.append(chunk)

        matching_chunks = matching_chunks[:top_k]

        return {
            "documents": [
                [chunk["text"] for chunk in matching_chunks]
            ],
            "metadatas": [
                [
                    {
                        "page_number": chunk["page_number"],
                        "source": chunk["source"],
                        "document_id": chunk["document_id"],
                        "version": chunk["version"]
                    }
                    for chunk in matching_chunks
                ]
            ],
            "distances": [
                [0.1 for _ in matching_chunks]
            ],
            "ids": [
                [chunk["chunk_id"] for chunk in matching_chunks]
            ]
        }


class FailingDocumentRegistry(DocumentRegistry):
    def commit_document(self, inspection):
        raise RuntimeError("Simulated registry commitment failure.")


class MockAnswerGenerator:
    def generate_answer(self, question, retrieved_chunks):
        return "Mock answer."


class MockAnswerabilityChecker:
    def check_answerability(self, question, retrieved_chunks):
        return {
            "status": "supported",
            "explanation": "Mock evidence."
        }


class MockCitationValidator:
    def validate(self, answer, retrieved_chunks):
        return {
            "valid": True,
            "reason": "Mock citation validation.",
            "invalid_citations": []
        }


def create_pipeline(tmp_path, registry=None):
    vector_store = MockVectorStore()

    document_registry = registry or DocumentRegistry(
        tmp_path / "document_registry.db"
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


def create_test_pdf(tmp_path, content):
    pdf_path = tmp_path / "refund_policy.pdf"
    pdf_path.write_bytes(content)
    return pdf_path


def mock_pdf_extraction(monkeypatch):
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


def test_new_document_is_ingested_and_unchanged_document_is_skipped(
    tmp_path,
    monkeypatch
):
    mock_pdf_extraction(monkeypatch)

    pipeline, vector_store, registry = create_pipeline(tmp_path)

    pdf_path = create_test_pdf(
        tmp_path,
        b"Refunds are available within 14 days."
    )

    first_result = pipeline.ingest_pdf(pdf_path)

    assert first_result["status"] == "success"
    assert first_result["version"] == 1
    assert first_result["chunks_created"] > 0
    assert len(vector_store.documents) > 0

    second_result = pipeline.ingest_pdf(pdf_path)

    assert second_result["status"] == "unchanged"
    assert second_result["chunks_created"] == 0
    assert vector_store.add_calls == 1

    inspection = registry.inspect_document(pdf_path)

    assert inspection["status"] == "unchanged"
    assert inspection["version"] == 1


def test_updated_document_replaces_previous_version(
    tmp_path,
    monkeypatch
):
    mock_pdf_extraction(monkeypatch)

    pipeline, vector_store, registry = create_pipeline(tmp_path)

    pdf_path = create_test_pdf(
        tmp_path,
        b"Refunds are available within 14 days."
    )

    first_result = pipeline.ingest_pdf(pdf_path)

    assert first_result["version"] == 1

    pdf_path.write_bytes(
        b"Refunds are available within 30 days."
    )

    second_result = pipeline.ingest_pdf(pdf_path)

    assert second_result["status"] == "success"
    assert second_result["version"] == 2

    stored_versions = {
        key[1] for key in vector_store.documents
    }

    assert stored_versions == {2}

    inspection = registry.inspect_document(pdf_path)

    assert inspection["status"] == "unchanged"
    assert inspection["version"] == 2


def test_vector_storage_failure_does_not_commit_document(
    tmp_path,
    monkeypatch
):
    mock_pdf_extraction(monkeypatch)

    pipeline, vector_store, registry = create_pipeline(tmp_path)

    pdf_path = create_test_pdf(
        tmp_path,
        b"Refunds are available within 14 days."
    )

    vector_store.fail_add = True

    with pytest.raises(
        RuntimeError,
        match="Simulated vector storage failure"
    ):
        pipeline.ingest_pdf(pdf_path)

    inspection = registry.inspect_document(pdf_path)

    assert inspection["status"] == "new"
    assert len(vector_store.documents) == 0


def test_registry_commit_failure_removes_staged_vectors(
    tmp_path,
    monkeypatch
):
    mock_pdf_extraction(monkeypatch)

    registry = FailingDocumentRegistry(
        tmp_path / "document_registry.db"
    )

    pipeline, vector_store, registry = create_pipeline(
        tmp_path,
        registry=registry
    )

    pdf_path = create_test_pdf(
        tmp_path,
        b"Refunds are available within 14 days."
    )

    with pytest.raises(
        RuntimeError,
        match="Simulated registry commitment failure"
    ):
        pipeline.ingest_pdf(pdf_path)

    assert len(vector_store.documents) == 0

    inspection = registry.inspect_document(pdf_path)

    assert inspection["status"] == "new"


def test_failed_old_version_cleanup_reports_pending_status(
    tmp_path,
    monkeypatch
):
    mock_pdf_extraction(monkeypatch)

    pipeline, vector_store, registry = create_pipeline(tmp_path)

    pdf_path = create_test_pdf(
        tmp_path,
        b"Refunds are available within 14 days."
    )

    first_result = pipeline.ingest_pdf(pdf_path)

    assert first_result["version"] == 1

    pdf_path.write_bytes(
        b"Refunds are available within 30 days."
    )

    vector_store.fail_delete = True

    second_result = pipeline.ingest_pdf(pdf_path)

    assert second_result["status"] == "success_cleanup_pending"
    assert second_result["version"] == 2

    stored_versions = {
        key[1] for key in vector_store.documents
    }

    assert stored_versions == {1, 2}

    inspection = registry.inspect_document(pdf_path)

    assert inspection["status"] == "unchanged"
    assert inspection["version"] == 2


def test_old_version_is_not_retrieved_when_cleanup_fails(
    tmp_path,
    monkeypatch
):
    mock_pdf_extraction(monkeypatch)

    pipeline, vector_store, registry = create_pipeline(tmp_path)

    pdf_path = create_test_pdf(
        tmp_path,
        b"Refunds are available within 14 days."
    )

    first_result = pipeline.ingest_pdf(pdf_path)

    assert first_result["version"] == 1

    pdf_path.write_bytes(
        b"Refunds are available within 30 days."
    )

    vector_store.fail_delete = True

    second_result = pipeline.ingest_pdf(pdf_path)

    assert second_result["status"] == "success_cleanup_pending"

    stored_versions = {
        key[1] for key in vector_store.documents
    }

    assert stored_versions == {1, 2}

    result = pipeline.ask(
        question="What is the refund period?",
        top_k=5
    )

    assert vector_store.last_active_document_versions == {
        first_result["document_id"]: 2
    }

    assert len(result["sources"]) == 1
    assert "30 days" in result["sources"][0]["text"]
    assert "14 days" not in result["sources"][0]["text"]

    assert any(
        key[1] == 1
        for key in vector_store.documents
    )

    assert result["answer"] == "Mock answer."


def test_document_deletion_removes_vectors_and_registry_record(
    tmp_path,
    monkeypatch
):
    mock_pdf_extraction(monkeypatch)

    pipeline, vector_store, registry = create_pipeline(tmp_path)

    pdf_path = create_test_pdf(
        tmp_path,
        b"Refunds are available within 14 days."
    )

    ingestion = pipeline.ingest_pdf(pdf_path)
    document_id = ingestion["document_id"]

    assert len(vector_store.documents) > 0

    result = pipeline.delete_document(document_id)

    assert result["status"] == "deleted"
    assert result["document_id"] == document_id
    assert result["chunks_deleted"] > 0

    assert len(vector_store.documents) == 0
    assert registry.get_active_document_versions() == {}
    assert registry.get_pending_deletions() == []


def test_deletion_failure_excludes_document_and_allows_retry(
    tmp_path,
    monkeypatch
):
    mock_pdf_extraction(monkeypatch)

    pipeline, vector_store, registry = create_pipeline(tmp_path)

    pdf_path = create_test_pdf(
        tmp_path,
        b"Refunds are available within 14 days."
    )

    ingestion = pipeline.ingest_pdf(pdf_path)
    document_id = ingestion["document_id"]

    original_chunk_count = len(vector_store.documents)

    assert original_chunk_count > 0

    vector_store.fail_delete = True

    failed_result = pipeline.delete_document(document_id)

    assert failed_result["status"] == "deletion_pending"
    assert failed_result["document_id"] == document_id

    # Vectors still exist, but the registry excludes the document.
    assert len(vector_store.documents) == original_chunk_count
    assert registry.get_active_document_versions() == {}

    assert registry.get_pending_deletions() == [
        {
            "document_id": document_id,
            "filename": "refund_policy.pdf",
            "version": 1
        }
    ]

    # The document cannot be re-ingested while deletion is pending.
    with pytest.raises(ValueError, match="pending deletion"):
        pipeline.ingest_pdf(pdf_path)

    # Retry after the simulated storage failure is resolved.
    vector_store.fail_delete = False

    retry_result = pipeline.delete_document(document_id)

    assert retry_result["status"] == "deleted"
    assert retry_result["chunks_deleted"] == original_chunk_count

    assert len(vector_store.documents) == 0
    assert registry.get_active_document_versions() == {}
    assert registry.get_pending_deletions() == []


def test_deleting_nonexistent_document_returns_not_found(tmp_path):
    pipeline, vector_store, registry = create_pipeline(tmp_path)

    result = pipeline.delete_document("nonexistent-document-id")

    assert result == {
        "document_id": "nonexistent-document-id",
        "status": "not_found"
    }

    assert len(vector_store.documents) == 0
    assert registry.get_active_document_versions() == {}
