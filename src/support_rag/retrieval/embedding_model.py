
from sentence_transformers import SentenceTransformer


class EmbeddingModel:
    def __init__(self, model_name="intfloat/multilingual-e5-small"):
        self.model = SentenceTransformer(model_name)

    def embed_documents(self, texts):
        formatted_texts = [
            f"passage: {text}" for text in texts
        ]

        embeddings = self.model.encode(
            formatted_texts,
            normalize_embeddings=True
        )

        return embeddings

    def embed_query(self, query):
        formatted_query = f"query: {query}"

        embedding = self.model.encode(
            formatted_query,
            normalize_embeddings=True
        )

        return embedding
