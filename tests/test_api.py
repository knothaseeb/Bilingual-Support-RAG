
from pathlib import Path

from fastapi.testclient import TestClient

from api.main import create_app
from api.services.document_storage import DocumentStorage


VALID_PDF = b"%PDF-1.4\nTest PDF content"


class FakeDocumentRegistry:
    def __init__(self):
        self.documents = []

    def list_documents(self):
        return self.documents

    def get_document(self, document_id):
        for document in self.documents:
            if document["document_id"] == document_id:
                return document

        return None


class FakeRAGPipeline:
    def __init__(self):
        self.document_registry = FakeDocumentRegistry()
        self.ingested_paths = []
        self.deleted_document_ids = []
        self.asked_questions = []

        self.ask_result = {
            "question": "What is the refund period?",
            "answer": "The refund period is 14 days. [Source: refund_policy.pdf, Page 1]",
            "sources": [
                {
                    "text": "Customers may request a refund within 14 days.",
                    "page_number": 1,
                    "source": "refund_policy.pdf",
                    "distance": 0.15
                }
            ],
            "answerability": {
                "status": "supported",
                "explanation": "The policy explicitly states the refund period."
            },
            "citation_validation": {
                "valid": True,
                "invalid_citations": []
            }
        }

        self.ask_error = None

    def ingest_pdf(self, pdf_path):
        pdf_path = Path(pdf_path)
        self.ingested_paths.append(pdf_path)

        document = {
            "document_id": "test-document-id",
            "filename": pdf_path.name,
            "version": 1,
            "status": "active"
        }

        self.document_registry.documents = [
            {
                **document,
                "file_path": str(pdf_path.resolve())
            }
        ]

        return {
            "document": pdf_path.name,
            "document_id": "test-document-id",
            "version": 1,
            "chunks_created": 2,
            "status": "success"
        }

    def delete_document(self, document_id):
        self.deleted_document_ids.append(document_id)

        self.document_registry.documents = [
            document
            for document in self.document_registry.documents
            if document["document_id"] != document_id
        ]

        return {
            "document_id": document_id,
            "status": "deleted"
        }

    def ask(self, question, top_k=3):
        self.asked_questions.append({
            "question": question,
            "top_k": top_k
        })

        if self.ask_error:
            raise self.ask_error

        result = dict(self.ask_result)
        result["question"] = question

        return result


def create_test_app(tmp_path, pipeline=None):
    pipeline = pipeline or FakeRAGPipeline()

    app = create_app(
        pipeline_factory=lambda: pipeline,
        storage_factory=lambda: DocumentStorage(
            tmp_path / "documents"
        )
    )

    return app, pipeline


# --------------------------------------------------
# PUBLIC ACCESS AND STARTUP TESTS
# --------------------------------------------------

def test_health_endpoint_is_public():
    app = create_app(
        pipeline_factory=FakeRAGPipeline
    )

    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200

    assert response.json() == {
        "status": "healthy",
        "service": "Bilingual Support & Policy RAG Service"
    }


def test_pipeline_initializes_once_during_startup():
    initialized_pipelines = []

    def fake_pipeline_factory():
        pipeline = FakeRAGPipeline()
        initialized_pipelines.append(pipeline)
        return pipeline

    app = create_app(
        pipeline_factory=fake_pipeline_factory
    )

    with TestClient(app):
        assert isinstance(
            app.state.rag_pipeline,
            FakeRAGPipeline
        )

    assert len(initialized_pipelines) == 1


# --------------------------------------------------
# PUBLIC DOCUMENT API TESTS
# --------------------------------------------------

def test_document_upload_endpoint(tmp_path):
    app, pipeline = create_test_app(tmp_path)

    with TestClient(app) as client:
        response = client.post(
            "/documents/upload",
            files={
                "file": (
                    "refund_policy.pdf",
                    VALID_PDF,
                    "application/pdf"
                )
            }
        )

    assert response.status_code == 200

    data = response.json()

    assert data["filename"] == "refund_policy.pdf"
    assert data["document_id"] == "test-document-id"
    assert data["status"] == "success"

    stored_file = (
        tmp_path /
        "documents" /
        "refund_policy.pdf"
    )

    assert stored_file.exists()
    assert pipeline.ingested_paths == [stored_file]


def test_document_upload_rejects_invalid_pdf(tmp_path):
    app, pipeline = create_test_app(tmp_path)

    with TestClient(app) as client:
        response = client.post(
            "/documents/upload",
            files={
                "file": (
                    "invalid.pdf",
                    b"This is not a PDF",
                    "application/pdf"
                )
            }
        )

    assert response.status_code == 400
    assert "PDF signature" in response.json()["detail"]
    assert pipeline.ingested_paths == []


def test_document_listing_endpoint(tmp_path):
    app, pipeline = create_test_app(tmp_path)

    pipeline.document_registry.documents = [
        {
            "document_id": "doc-123",
            "filename": "refund_policy.pdf",
            "version": 1,
            "status": "active"
        }
    ]

    with TestClient(app) as client:
        response = client.get("/documents")

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 1
    assert data["documents"][0]["document_id"] == "doc-123"
    assert "file_path" not in data["documents"][0]


def test_document_deletion_endpoint_removes_managed_file(tmp_path):
    app, pipeline = create_test_app(tmp_path)

    stored_file = (
        tmp_path /
        "documents" /
        "refund_policy.pdf"
    )

    stored_file.parent.mkdir(parents=True)
    stored_file.write_bytes(VALID_PDF)

    pipeline.document_registry.documents = [
        {
            "document_id": "doc-123",
            "filename": "refund_policy.pdf",
            "file_path": str(stored_file.resolve())
        }
    ]

    with TestClient(app) as client:
        response = client.delete("/documents/doc-123")

    assert response.status_code == 200
    assert response.json()["status"] == "deleted"

    assert not stored_file.exists()
    assert pipeline.deleted_document_ids == ["doc-123"]


def test_document_deletion_returns_404_for_unknown_id(tmp_path):
    app, pipeline = create_test_app(tmp_path)

    with TestClient(app) as client:
        response = client.delete("/documents/unknown-document")

    assert response.status_code == 404
    assert response.json()["detail"] == "Document not found."

    assert pipeline.deleted_document_ids == []


def test_document_deletion_preserves_file_outside_managed_storage(tmp_path):
    app, pipeline = create_test_app(tmp_path)

    external_file = tmp_path / "external_policy.pdf"
    external_file.write_bytes(VALID_PDF)

    pipeline.document_registry.documents = [
        {
            "document_id": "external-doc",
            "filename": "external_policy.pdf",
            "file_path": str(external_file.resolve())
        }
    ]

    with TestClient(app) as client:
        response = client.delete("/documents/external-doc")

    assert response.status_code == 200
    assert response.json()["status"] == "deleted"

    assert external_file.exists()


# --------------------------------------------------
# PUBLIC CHAT API TESTS
# --------------------------------------------------

def test_chat_endpoint_is_public_without_api_key(tmp_path):
    app, pipeline = create_test_app(tmp_path)

    with TestClient(app) as client:
        response = client.post(
            "/chat",
            json={"question": "What is the refund period?"}
        )

    assert response.status_code == 200
    assert len(pipeline.asked_questions) == 1


def test_chat_endpoint_returns_supported_answer(tmp_path):
    app, pipeline = create_test_app(tmp_path)

    with TestClient(app) as client:
        response = client.post(
            "/chat",
            json={
                "question": "What is the refund period?",
                "top_k": 3
            }
        )

    assert response.status_code == 200

    data = response.json()

    assert data["answerability"]["status"] == "supported"
    assert "14 days" in data["answer"]
    assert data["citation_validation"]["valid"] is True
    assert len(data["sources"]) == 1

    assert pipeline.asked_questions == [
        {
            "question": "What is the refund period?",
            "top_k": 3
        }
    ]


def test_chat_endpoint_returns_abstention(tmp_path):
    app, pipeline = create_test_app(tmp_path)

    pipeline.ask_result = {
        "question": "Who is the company CEO?",
        "answer": (
            "I couldn't find sufficient information in the "
            "available documents to answer this question."
        ),
        "sources": [],
        "answerability": {
            "status": "insufficient",
            "explanation": "The documents do not contain this information."
        },
        "citation_validation": None
    }

    with TestClient(app) as client:
        response = client.post(
            "/chat",
            json={
                "question": "Who is the company CEO?"
            }
        )

    assert response.status_code == 200

    data = response.json()

    assert data["answerability"]["status"] == "insufficient"
    assert data["citation_validation"] is None
    assert "couldn't find sufficient information" in data["answer"].lower()


def test_chat_endpoint_accepts_roman_urdu(tmp_path):
    app, pipeline = create_test_app(tmp_path)

    question = "Refund kitne din mein mil sakta hai?"

    with TestClient(app) as client:
        response = client.post(
            "/chat",
            json={
                "question": question,
                "top_k": 5
            }
        )

    assert response.status_code == 200
    assert response.json()["question"] == question

    assert pipeline.asked_questions == [
        {
            "question": question,
            "top_k": 5
        }
    ]


def test_chat_endpoint_rejects_empty_question(tmp_path):
    app, pipeline = create_test_app(tmp_path)

    with TestClient(app) as client:
        response = client.post(
            "/chat",
            json={
                "question": "   "
            }
        )

    assert response.status_code == 400
    assert response.json()["detail"] == "Question cannot be empty."
    assert pipeline.asked_questions == []


def test_chat_endpoint_rejects_invalid_top_k(tmp_path):
    app, pipeline = create_test_app(tmp_path)

    with TestClient(app) as client:
        response = client.post(
            "/chat",
            json={
                "question": "What is the refund period?",
                "top_k": 0
            }
        )

    assert response.status_code == 422
    assert pipeline.asked_questions == []


def test_chat_endpoint_handles_pipeline_error(tmp_path):
    app, pipeline = create_test_app(tmp_path)

    pipeline.ask_error = RuntimeError(
        "Simulated internal failure."
    )

    with TestClient(app) as client:
        response = client.post(
            "/chat",
            json={
                "question": "What is the refund period?"
            }
        )

    assert response.status_code == 500
    assert response.json()["detail"] == (
        "The chat request could not be processed."
    )
