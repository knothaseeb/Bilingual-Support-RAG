
import pytest

from support_rag.retrieval.embedding_model import EmbeddingModel
from support_rag.retrieval.vector_store import VectorStore


@pytest.fixture(scope="module")
def embedding_model():
    return EmbeddingModel()


def create_test_chunks(
    document_id,
    source,
    texts,
    version=1
):
    chunks = []

    for index, text in enumerate(texts, start=1):
        chunks.append({
            "chunk_id": f"{document_id}_v{version}_{index}",
            "document_id": document_id,
            "version": version,
            "page_number": index,
            "source": source,
            "text": text
        })

    return chunks


def test_store_and_search_documents(tmp_path, embedding_model):
    chunks = create_test_chunks(
        document_id="document_1",
        source="sample.pdf",
        texts=[
            "Customers can request a refund within 14 days."
        ]
    )

    document_embeddings = embedding_model.embed_documents(
        [chunk["text"] for chunk in chunks]
    )

    vector_store = VectorStore(
        storage_path=str(tmp_path / "chroma_db")
    )

    vector_store.add_documents(chunks, document_embeddings)

    query_embedding = embedding_model.embed_query(
        "How long do customers have to request a refund?"
    )

    results = vector_store.search(query_embedding, top_k=1)

    assert len(results["documents"][0]) == 1
    assert "14 days" in results["documents"][0][0]
    assert results["metadatas"][0][0]["page_number"] == 1
    assert results["metadatas"][0][0]["source"] == "sample.pdf"
    assert results["metadatas"][0][0]["document_id"] == "document_1"
    assert results["metadatas"][0][0]["version"] == 1


def test_get_document_chunks(tmp_path, embedding_model):
    chunks = create_test_chunks(
        document_id="document_1",
        source="refund_policy.pdf",
        texts=[
            "Refunds are available within 14 days.",
            "Refund requests require an order number."
        ]
    )

    embeddings = embedding_model.embed_documents(
        [chunk["text"] for chunk in chunks]
    )

    vector_store = VectorStore(
        storage_path=str(tmp_path / "chroma_db")
    )

    vector_store.add_documents(chunks, embeddings)

    results = vector_store.get_document_chunks("document_1")

    assert len(results["ids"]) == 2
    assert all(
        metadata["document_id"] == "document_1"
        for metadata in results["metadatas"]
    )


def test_delete_document_preserves_other_documents(
    tmp_path,
    embedding_model
):
    document_1_chunks = create_test_chunks(
        document_id="document_1",
        source="refund_policy.pdf",
        texts=[
            "Customers can request refunds within 14 days."
        ]
    )

    document_2_chunks = create_test_chunks(
        document_id="document_2",
        source="delivery_policy.pdf",
        texts=[
            "Standard delivery takes 3 to 5 business days."
        ]
    )

    all_chunks = document_1_chunks + document_2_chunks

    embeddings = embedding_model.embed_documents(
        [chunk["text"] for chunk in all_chunks]
    )

    vector_store = VectorStore(
        storage_path=str(tmp_path / "chroma_db")
    )

    vector_store.add_documents(all_chunks, embeddings)

    deletion_result = vector_store.delete_document("document_1")

    assert deletion_result["status"] == "deleted"
    assert deletion_result["chunks_deleted"] == 1

    remaining_document_1 = vector_store.get_document_chunks(
        "document_1"
    )

    remaining_document_2 = vector_store.get_document_chunks(
        "document_2"
    )

    assert len(remaining_document_1["ids"]) == 0
    assert len(remaining_document_2["ids"]) == 1


def test_delete_nonexistent_document(tmp_path):
    vector_store = VectorStore(
        storage_path=str(tmp_path / "chroma_db")
    )

    result = vector_store.delete_document("nonexistent_document")

    assert result["status"] == "deleted"
    assert result["chunks_deleted"] == 0


def test_delete_document_version_preserves_other_versions(
    tmp_path,
    embedding_model
):
    version_1_chunks = create_test_chunks(
        document_id="document_1",
        source="refund_policy.pdf",
        texts=["Refunds are available within 14 days."],
        version=1
    )

    version_2_chunks = create_test_chunks(
        document_id="document_1",
        source="refund_policy.pdf",
        texts=["Refunds are available within 30 days."],
        version=2
    )

    all_chunks = version_1_chunks + version_2_chunks

    embeddings = embedding_model.embed_documents(
        [chunk["text"] for chunk in all_chunks]
    )

    vector_store = VectorStore(
        storage_path=str(tmp_path / "chroma_db")
    )

    vector_store.add_documents(all_chunks, embeddings)

    result = vector_store.delete_document_version(
        document_id="document_1",
        version=1
    )

    assert result["chunks_deleted"] == 1

    remaining_chunks = vector_store.get_document_chunks("document_1")

    assert len(remaining_chunks["ids"]) == 1
    assert remaining_chunks["metadatas"][0]["version"] == 2
    assert "30 days" in remaining_chunks["documents"][0]


def test_delete_nonexistent_document_version(tmp_path):
    vector_store = VectorStore(
        storage_path=str(tmp_path / "chroma_db")
    )

    result = vector_store.delete_document_version(
        document_id="document_1",
        version=1
    )

    assert result["chunks_deleted"] == 0
    assert result["status"] == "deleted"


def test_invalid_document_version_raises_error(tmp_path):
    vector_store = VectorStore(
        storage_path=str(tmp_path / "chroma_db")
    )

    with pytest.raises(ValueError, match="Version"):
        vector_store.delete_document_version(
            document_id="document_1",
            version=0
        )


def test_empty_search_returns_empty_results(tmp_path):
    vector_store = VectorStore(
        storage_path=str(tmp_path / "chroma_db")
    )

    result = vector_store.search(
        query_embedding=[0.1, 0.2, 0.3],
        top_k=3
    )

    assert result["documents"] == [[]]
    assert result["metadatas"] == [[]]
    assert result["distances"] == [[]]
    assert result["ids"] == [[]]


def test_invalid_top_k_raises_error(tmp_path):
    vector_store = VectorStore(
        storage_path=str(tmp_path / "chroma_db")
    )

    with pytest.raises(ValueError, match="top_k"):
        vector_store.search(
            query_embedding=[0.1, 0.2, 0.3],
            top_k=0
        )


def test_empty_document_id_raises_error(tmp_path):
    vector_store = VectorStore(
        storage_path=str(tmp_path / "chroma_db")
    )

    with pytest.raises(ValueError, match="Document ID"):
        vector_store.get_document_chunks("")

    with pytest.raises(ValueError, match="Document ID"):
        vector_store.delete_document("")

    with pytest.raises(ValueError, match="Document ID"):
        vector_store.delete_document_version("", 1)


def test_search_returns_only_active_document_version(
    tmp_path,
    embedding_model
):
    version_1 = create_test_chunks(
        document_id="refund_document",
        source="refund_policy.pdf",
        texts=["Refunds are available within 14 days."],
        version=1
    )

    version_2 = create_test_chunks(
        document_id="refund_document",
        source="refund_policy.pdf",
        texts=["Refunds are available within 30 days."],
        version=2
    )

    all_chunks = version_1 + version_2

    embeddings = embedding_model.embed_documents(
        [chunk["text"] for chunk in all_chunks]
    )

    vector_store = VectorStore(
        storage_path=str(tmp_path / "chroma_db")
    )

    vector_store.add_documents(all_chunks, embeddings)

    query_embedding = embedding_model.embed_query(
        "What is the refund period?"
    )

    results = vector_store.search(
        query_embedding,
        top_k=5,
        active_document_versions={
            "refund_document": 2
        }
    )

    assert len(results["documents"][0]) == 1
    assert results["metadatas"][0][0]["version"] == 2
    assert "30 days" in results["documents"][0][0]


def test_search_supports_multiple_active_documents(
    tmp_path,
    embedding_model
):
    refund_chunks = create_test_chunks(
        document_id="refund_document",
        source="refund_policy.pdf",
        texts=["Refunds are available within 30 days."],
        version=2
    )

    delivery_chunks = create_test_chunks(
        document_id="delivery_document",
        source="delivery_policy.pdf",
        texts=["Standard delivery takes 3 to 5 business days."],
        version=1
    )

    all_chunks = refund_chunks + delivery_chunks

    embeddings = embedding_model.embed_documents(
        [chunk["text"] for chunk in all_chunks]
    )

    vector_store = VectorStore(
        storage_path=str(tmp_path / "chroma_db")
    )

    vector_store.add_documents(all_chunks, embeddings)

    query_embedding = embedding_model.embed_query(
        "What are the company policies?"
    )

    results = vector_store.search(
        query_embedding,
        top_k=5,
        active_document_versions={
            "refund_document": 2,
            "delivery_document": 1
        }
    )

    returned_document_ids = {
        metadata["document_id"]
        for metadata in results["metadatas"][0]
    }

    assert returned_document_ids == {
        "refund_document",
        "delivery_document"
    }


def test_search_with_no_active_documents_returns_empty_results(
    tmp_path,
    embedding_model
):
    chunks = create_test_chunks(
        document_id="refund_document",
        source="refund_policy.pdf",
        texts=["Refunds are available within 14 days."]
    )

    embeddings = embedding_model.embed_documents(
        [chunk["text"] for chunk in chunks]
    )

    vector_store = VectorStore(
        storage_path=str(tmp_path / "chroma_db")
    )

    vector_store.add_documents(chunks, embeddings)

    query_embedding = embedding_model.embed_query(
        "What is the refund period?"
    )

    results = vector_store.search(
        query_embedding,
        top_k=3,
        active_document_versions={}
    )

    assert results["documents"] == [[]]
    assert results["metadatas"] == [[]]
    assert results["distances"] == [[]]
    assert results["ids"] == [[]]
