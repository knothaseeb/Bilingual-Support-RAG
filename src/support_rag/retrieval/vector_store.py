
import chromadb

from pathlib import Path


class VectorStore:
    def __init__(self, storage_path="storage/chroma_db"):
        storage_path = Path(storage_path)
        storage_path.mkdir(parents=True, exist_ok=True)

        self.client = chromadb.PersistentClient(
            path=str(storage_path)
        )

        self.collection = self.client.get_or_create_collection(
            name="support_documents",
            metadata={"hnsw:space": "cosine"}
        )

    @staticmethod
    def _to_list(value):
        if hasattr(value, "tolist"):
            return value.tolist()

        return list(value)

    def add_documents(self, chunks, embeddings):
        if len(chunks) != len(embeddings):
            raise ValueError(
                "The number of chunks must match the number of embeddings."
            )

        if not chunks:
            return

        ids = [
            f"chunk_{chunk['chunk_id']}"
            for chunk in chunks
        ]

        documents = [
            chunk["text"]
            for chunk in chunks
        ]

        metadatas = [
            {
                "page_number": chunk["page_number"],
                "source": chunk.get("source", "unknown"),
                "document_id": chunk.get("document_id", "unknown"),
                "version": chunk.get("version", 1)
            }
            for chunk in chunks
        ]

        embedding_lists = [
            self._to_list(embedding)
            for embedding in embeddings
        ]

        self.collection.upsert(
            ids=ids,
            documents=documents,
            embeddings=embedding_lists,
            metadatas=metadatas
        )

    def get_document_chunks(self, document_id):
        if not isinstance(document_id, str) or not document_id.strip():
            raise ValueError("Document ID cannot be empty.")

        return self.collection.get(
            where={"document_id": document_id},
            include=["documents", "metadatas"]
        )

    def delete_document_version(self, document_id, version):
        if not isinstance(document_id, str) or not document_id.strip():
            raise ValueError("Document ID cannot be empty.")

        if not isinstance(version, int) or version <= 0:
            raise ValueError("Version must be a positive integer.")

        existing_chunks = self.collection.get(
            where={
                "$and": [
                    {"document_id": document_id},
                    {"version": version}
                ]
            },
            include=["metadatas"]
        )

        chunk_ids = existing_chunks["ids"]

        if chunk_ids:
            self.collection.delete(ids=chunk_ids)

        return {
            "document_id": document_id,
            "version": version,
            "chunks_deleted": len(chunk_ids),
            "status": "deleted"
        }

    def delete_document(self, document_id):
        if not isinstance(document_id, str) or not document_id.strip():
            raise ValueError("Document ID cannot be empty.")

        existing_chunks = self.collection.get(
            where={"document_id": document_id},
            include=["metadatas"]
        )

        chunk_ids = existing_chunks["ids"]

        if chunk_ids:
            self.collection.delete(ids=chunk_ids)

        return {
            "document_id": document_id,
            "chunks_deleted": len(chunk_ids),
            "status": "deleted"
        }

    def search(
        self,
        query_embedding,
        top_k=3,
        active_document_versions=None
    ):
        if top_k <= 0:
            raise ValueError("top_k must be greater than zero.")

        collection_count = self.collection.count()

        if collection_count == 0:
            return {
                "documents": [[]],
                "metadatas": [[]],
                "distances": [[]],
                "ids": [[]]
            }

        where_filter = None

        if active_document_versions is not None:
            if not isinstance(active_document_versions, dict):
                raise ValueError(
                    "Active document versions must be a dictionary."
                )

            if not active_document_versions:
                return {
                    "documents": [[]],
                    "metadatas": [[]],
                    "distances": [[]],
                    "ids": [[]]
                }

            version_conditions = [
                {
                    "$and": [
                        {"document_id": document_id},
                        {"version": version}
                    ]
                }
                for document_id, version in active_document_versions.items()
            ]

            where_filter = (
                version_conditions[0]
                if len(version_conditions) == 1
                else {"$or": version_conditions}
            )

        query_embedding_list = self._to_list(query_embedding)

        search_arguments = {
            "query_embeddings": [query_embedding_list],
            "n_results": min(top_k, collection_count)
        }

        if where_filter is not None:
            search_arguments["where"] = where_filter

        return self.collection.query(**search_arguments)
