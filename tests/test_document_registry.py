
import pytest

from support_rag.ingestion.document_registry import DocumentRegistry


def create_pdf(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return path


def register_document(registry, pdf_path):
    inspection = registry.inspect_document(pdf_path)
    registry.commit_document(inspection)
    return inspection["document_id"]


def test_register_new_document(tmp_path):
    registry = DocumentRegistry(tmp_path / "registry.db")

    pdf_path = create_pdf(
        tmp_path / "refund_policy.pdf",
        b"Original refund policy"
    )

    inspection = registry.inspect_document(pdf_path)

    assert inspection["status"] == "new"
    assert inspection["version"] == 1

    result = registry.commit_document(inspection)

    assert result["status"] == "registered"
    assert result["filename"] == "refund_policy.pdf"
    assert result["version"] == 1
    assert result["document_id"] == inspection["document_id"]


def test_register_unchanged_document(tmp_path):
    registry = DocumentRegistry(tmp_path / "registry.db")

    pdf_path = create_pdf(
        tmp_path / "refund_policy.pdf",
        b"Original refund policy"
    )

    first_inspection = registry.inspect_document(pdf_path)
    first_result = registry.commit_document(first_inspection)

    second_inspection = registry.inspect_document(pdf_path)

    assert first_result["status"] == "registered"
    assert second_inspection["status"] == "unchanged"
    assert second_inspection["document_id"] == first_result["document_id"]


def test_update_modified_document(tmp_path):
    registry = DocumentRegistry(tmp_path / "registry.db")

    pdf_path = create_pdf(
        tmp_path / "refund_policy.pdf",
        b"Original refund policy"
    )

    first_inspection = registry.inspect_document(pdf_path)
    first_result = registry.commit_document(first_inspection)

    pdf_path.write_bytes(
        b"Updated refund policy with new conditions"
    )

    second_inspection = registry.inspect_document(pdf_path)

    assert second_inspection["status"] == "updated"
    assert second_inspection["version"] == 2

    second_result = registry.commit_document(second_inspection)

    assert second_result["document_id"] == first_result["document_id"]
    assert second_result["version"] == 2


def test_different_filename_same_content_is_duplicate(tmp_path):
    registry = DocumentRegistry(tmp_path / "registry.db")

    first_pdf = create_pdf(
        tmp_path / "refund_policy.pdf",
        b"Original refund policy"
    )

    second_pdf = create_pdf(
        tmp_path / "refund_policy_final.pdf",
        b"Original refund policy"
    )

    first_inspection = registry.inspect_document(first_pdf)
    registry.commit_document(first_inspection)

    second_inspection = registry.inspect_document(second_pdf)

    assert second_inspection["status"] == "duplicate"
    assert second_inspection["duplicate_of"] == "refund_policy.pdf"


def test_different_filename_modified_content_is_separate_document(tmp_path):
    registry = DocumentRegistry(tmp_path / "registry.db")

    first_pdf = create_pdf(
        tmp_path / "refund_policy.pdf",
        b"Original refund policy"
    )

    second_pdf = create_pdf(
        tmp_path / "refund_policy_final.pdf",
        b"Updated refund policy with new conditions"
    )

    first_inspection = registry.inspect_document(first_pdf)
    second_inspection = registry.inspect_document(second_pdf)

    assert first_inspection["status"] == "new"
    assert second_inspection["status"] == "new"
    assert first_inspection["document_id"] != second_inspection["document_id"]


def test_failed_ingestion_does_not_modify_registry(tmp_path):
    registry = DocumentRegistry(tmp_path / "registry.db")

    pdf_path = create_pdf(
        tmp_path / "refund_policy.pdf",
        b"Original refund policy"
    )

    inspection = registry.inspect_document(pdf_path)

    # Simulate ingestion failure by not committing.
    next_inspection = registry.inspect_document(pdf_path)

    assert inspection["status"] == "new"
    assert next_inspection["status"] == "new"
    assert inspection["document_id"] == next_inspection["document_id"]


def test_modified_document_is_not_committed_automatically(tmp_path):
    registry = DocumentRegistry(tmp_path / "registry.db")

    pdf_path = create_pdf(
        tmp_path / "refund_policy.pdf",
        b"Original refund policy"
    )

    first_inspection = registry.inspect_document(pdf_path)
    first_result = registry.commit_document(first_inspection)

    pdf_path.write_bytes(b"Updated refund policy")

    update_inspection = registry.inspect_document(pdf_path)

    # Inspection must not change the registered version.
    repeated_inspection = registry.inspect_document(pdf_path)

    assert update_inspection["status"] == "updated"
    assert repeated_inspection["status"] == "updated"
    assert repeated_inspection["version"] == 2
    assert first_result["version"] == 1


def test_missing_document(tmp_path):
    registry = DocumentRegistry(tmp_path / "registry.db")

    with pytest.raises(FileNotFoundError):
        registry.inspect_document(tmp_path / "missing.pdf")


def test_non_pdf_document(tmp_path):
    registry = DocumentRegistry(tmp_path / "registry.db")

    text_path = tmp_path / "document.txt"
    text_path.write_text("This is not a PDF.")

    with pytest.raises(ValueError):
        registry.inspect_document(text_path)


def test_commit_rejects_invalid_status(tmp_path):
    registry = DocumentRegistry(tmp_path / "registry.db")

    with pytest.raises(ValueError):
        registry.commit_document({
            "status": "unchanged"
        })


def test_commit_rejects_document_changed_after_inspection(tmp_path):
    registry = DocumentRegistry(tmp_path / "registry.db")

    pdf_path = create_pdf(
        tmp_path / "refund_policy.pdf",
        b"Original refund policy"
    )

    inspection = registry.inspect_document(pdf_path)

    # Modify the file after inspection but before commitment.
    pdf_path.write_bytes(
        b"Changed refund policy"
    )

    with pytest.raises(
        ValueError,
        match="Document changed after inspection"
    ):
        registry.commit_document(inspection)

    # The failed commitment must not register the document.
    next_inspection = registry.inspect_document(pdf_path)

    assert next_inspection["status"] == "new"
    assert next_inspection["document_id"] == inspection["document_id"]


def test_get_active_document_versions(tmp_path):
    registry = DocumentRegistry(tmp_path / "registry.db")

    refund_pdf = create_pdf(
        tmp_path / "refund_policy.pdf",
        b"Original refund policy"
    )

    delivery_pdf = create_pdf(
        tmp_path / "delivery_policy.pdf",
        b"Original delivery policy"
    )

    refund_v1 = registry.inspect_document(refund_pdf)
    delivery_v1 = registry.inspect_document(delivery_pdf)

    registry.commit_document(refund_v1)
    registry.commit_document(delivery_v1)

    # Update only the refund policy.
    refund_pdf.write_bytes(b"Updated refund policy")

    refund_v2 = registry.inspect_document(refund_pdf)
    registry.commit_document(refund_v2)

    active_versions = registry.get_active_document_versions()

    assert active_versions == {
        refund_v1["document_id"]: 2,
        delivery_v1["document_id"]: 1
    }


def test_mark_document_deleting(tmp_path):
    registry = DocumentRegistry(tmp_path / "registry.db")

    pdf_path = create_pdf(
        tmp_path / "refund_policy.pdf",
        b"Original refund policy"
    )

    document_id = register_document(registry, pdf_path)

    result = registry.mark_document_deleting(document_id)

    assert result["status"] == "deleting"
    assert result["document_id"] == document_id
    assert result["filename"] == "refund_policy.pdf"


def test_deleting_document_is_excluded_from_active_versions(tmp_path):
    registry = DocumentRegistry(tmp_path / "registry.db")

    refund_pdf = create_pdf(
        tmp_path / "refund_policy.pdf",
        b"Original refund policy"
    )

    delivery_pdf = create_pdf(
        tmp_path / "delivery_policy.pdf",
        b"Original delivery policy"
    )

    refund_id = register_document(registry, refund_pdf)
    delivery_id = register_document(registry, delivery_pdf)

    registry.mark_document_deleting(refund_id)

    active_versions = registry.get_active_document_versions()

    assert active_versions == {
        delivery_id: 1
    }


def test_pending_deletions_can_be_retrieved_and_retried(tmp_path):
    registry = DocumentRegistry(tmp_path / "registry.db")

    pdf_path = create_pdf(
        tmp_path / "refund_policy.pdf",
        b"Original refund policy"
    )

    document_id = register_document(registry, pdf_path)

    first_result = registry.mark_document_deleting(document_id)
    second_result = registry.mark_document_deleting(document_id)

    pending = registry.get_pending_deletions()

    assert first_result["status"] == "deleting"
    assert second_result["status"] == "deleting"

    assert pending == [
        {
            "document_id": document_id,
            "filename": "refund_policy.pdf",
            "version": 1
        }
    ]


def test_document_cannot_be_reingested_while_deletion_is_pending(tmp_path):
    registry = DocumentRegistry(tmp_path / "registry.db")

    pdf_path = create_pdf(
        tmp_path / "refund_policy.pdf",
        b"Original refund policy"
    )

    document_id = register_document(registry, pdf_path)

    registry.mark_document_deleting(document_id)

    with pytest.raises(
        ValueError,
        match="pending deletion"
    ):
        registry.inspect_document(pdf_path)


def test_document_record_cannot_be_deleted_before_marking(tmp_path):
    registry = DocumentRegistry(tmp_path / "registry.db")

    pdf_path = create_pdf(
        tmp_path / "refund_policy.pdf",
        b"Original refund policy"
    )

    document_id = register_document(registry, pdf_path)

    with pytest.raises(
        ValueError,
        match="marked for deletion first"
    ):
        registry.delete_document_record(document_id)

    assert registry.get_active_document_versions() == {
        document_id: 1
    }


def test_delete_document_record_after_marking(tmp_path):
    registry = DocumentRegistry(tmp_path / "registry.db")

    pdf_path = create_pdf(
        tmp_path / "refund_policy.pdf",
        b"Original refund policy"
    )

    document_id = register_document(registry, pdf_path)

    registry.mark_document_deleting(document_id)

    result = registry.delete_document_record(document_id)

    assert result["status"] == "deleted"
    assert result["document_id"] == document_id
    assert result["filename"] == "refund_policy.pdf"

    assert registry.get_active_document_versions() == {}
    assert registry.get_pending_deletions() == []
