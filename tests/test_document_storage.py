
import asyncio
import io

import pytest

from pathlib import Path
from starlette.datastructures import UploadFile

from api.services.document_storage import DocumentStorage


VALID_PDF = b"%PDF-1.4\nTest PDF content"


class FakePipeline:
    def __init__(self, status="success", should_fail=False):
        self.status = status
        self.should_fail = should_fail
        self.ingested_paths = []

    def ingest_pdf(self, pdf_path):
        pdf_path = Path(pdf_path)
        self.ingested_paths.append(pdf_path)

        if self.should_fail:
            raise RuntimeError("Simulated ingestion failure.")

        return {
            "document": pdf_path.name,
            "document_id": "test-document-id",
            "version": 1,
            "chunks_created": 2,
            "status": self.status
        }


def create_upload(filename, content):
    return UploadFile(
        filename=filename,
        file=io.BytesIO(content)
    )


def test_successful_upload_is_stored_persistently(tmp_path):
    storage = DocumentStorage(tmp_path / "documents")
    pipeline = FakePipeline()

    upload = create_upload(
        "refund_policy.pdf",
        VALID_PDF
    )

    result = asyncio.run(
        storage.upload_and_ingest(upload, pipeline)
    )

    stored_file = tmp_path / "documents" / "refund_policy.pdf"

    assert result["status"] == "success"
    assert stored_file.exists()
    assert stored_file.read_bytes() == VALID_PDF
    assert pipeline.ingested_paths == [stored_file]


def test_failed_ingestion_removes_new_upload(tmp_path):
    storage = DocumentStorage(tmp_path / "documents")
    pipeline = FakePipeline(should_fail=True)

    upload = create_upload(
        "refund_policy.pdf",
        VALID_PDF
    )

    with pytest.raises(
        RuntimeError,
        match="Simulated ingestion failure"
    ):
        asyncio.run(
            storage.upload_and_ingest(upload, pipeline)
        )

    stored_file = tmp_path / "documents" / "refund_policy.pdf"

    assert not stored_file.exists()


def test_failed_update_restores_previous_file(tmp_path):
    storage_path = tmp_path / "documents"
    storage = DocumentStorage(storage_path)

    stored_file = storage_path / "refund_policy.pdf"
    stored_file.write_bytes(b"%PDF-1.4\nOriginal document")

    pipeline = FakePipeline(should_fail=True)

    upload = create_upload(
        "refund_policy.pdf",
        b"%PDF-1.4\nUpdated document"
    )

    with pytest.raises(RuntimeError):
        asyncio.run(
            storage.upload_and_ingest(upload, pipeline)
        )

    assert stored_file.read_bytes() == (
        b"%PDF-1.4\nOriginal document"
    )


def test_duplicate_upload_restores_previous_file(tmp_path):
    storage_path = tmp_path / "documents"
    storage = DocumentStorage(storage_path)

    stored_file = storage_path / "refund_policy.pdf"
    original_content = b"%PDF-1.4\nOriginal document"
    stored_file.write_bytes(original_content)

    pipeline = FakePipeline(status="duplicate")

    upload = create_upload(
        "refund_policy.pdf",
        b"%PDF-1.4\nDuplicate document"
    )

    result = asyncio.run(
        storage.upload_and_ingest(upload, pipeline)
    )

    assert result["status"] == "duplicate"
    assert stored_file.read_bytes() == original_content


@pytest.mark.parametrize(
    "filename,content",
    [
        ("document.txt", VALID_PDF),
        ("document.pdf", b"This is not a PDF"),
        ("document.pdf", b"")
    ]
)
def test_invalid_upload_is_rejected(tmp_path, filename, content):
    storage = DocumentStorage(tmp_path / "documents")
    pipeline = FakePipeline()

    upload = create_upload(filename, content)

    with pytest.raises(ValueError):
        asyncio.run(
            storage.upload_and_ingest(upload, pipeline)
        )

    assert pipeline.ingested_paths == []


def test_upload_rejects_files_larger_than_limit(tmp_path):
    storage = DocumentStorage(tmp_path / "documents")
    pipeline = FakePipeline()

    oversized_content = (
        b"%PDF-1.4\n" +
        b"x" * DocumentStorage.MAX_FILE_SIZE
    )

    upload = create_upload(
        "large_document.pdf",
        oversized_content
    )

    with pytest.raises(
        ValueError,
        match="maximum allowed size"
    ):
        asyncio.run(
            storage.upload_and_ingest(upload, pipeline)
        )

    assert pipeline.ingested_paths == []
