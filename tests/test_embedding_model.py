
import numpy as np

from support_rag.retrieval.embedding_model import EmbeddingModel


def test_embed_documents_and_query():
    embedding_model = EmbeddingModel()

    documents = [
        "Customers can request a refund within 14 days.",
        "Our support team operates from 9 AM to 5 PM."
    ]

    query = "What is the refund period?"

    document_embeddings = embedding_model.embed_documents(documents)
    query_embedding = embedding_model.embed_query(query)

    assert document_embeddings.shape[0] == 2
    assert query_embedding.shape[0] == document_embeddings.shape[1]

    assert np.allclose(
        np.linalg.norm(document_embeddings, axis=1),
        1.0,
        atol=0.01
    )

    assert np.isclose(
        np.linalg.norm(query_embedding),
        1.0,
        atol=0.01
    )
