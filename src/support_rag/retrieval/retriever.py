
from support_rag.retrieval.embedding_model import EmbeddingModel
from support_rag.retrieval.vector_store import VectorStore


class Retriever:
    def __init__(
        self,
        embedding_model=None,
        vector_store=None,
        document_registry=None
    ):
        self.embedding_model = embedding_model or EmbeddingModel()
        self.vector_store = vector_store or VectorStore()
        self.document_registry = document_registry

    def retrieve(self, query, top_k=3):
        if not query or not query.strip():
            raise ValueError("Search query cannot be empty.")

        if top_k <= 0:
            raise ValueError("top_k must be greater than zero.")

        query_embedding = self.embedding_model.embed_query(query)

        active_document_versions = None

        if self.document_registry is not None:
            active_document_versions = (
                self.document_registry.get_active_document_versions()
            )

        results = self.vector_store.search(
            query_embedding=query_embedding,
            top_k=top_k,
            active_document_versions=active_document_versions
        )

        retrieved_chunks = []

        for i in range(len(results["documents"][0])):
            metadata = results["metadatas"][0][i]

            retrieved_chunks.append({
                "text": results["documents"][0][i],
                "page_number": metadata["page_number"],
                "source": metadata.get("source", "unknown"),
                "distance": results["distances"][0][i]
            })

        return retrieved_chunks
