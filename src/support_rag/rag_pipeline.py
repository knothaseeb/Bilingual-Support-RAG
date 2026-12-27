
from pathlib import Path

from support_rag.ingestion.document_loader import extract_text_from_pdf
from support_rag.ingestion.text_chunker import chunk_pages
from support_rag.ingestion.document_registry import DocumentRegistry

from support_rag.retrieval.embedding_model import EmbeddingModel
from support_rag.retrieval.vector_store import VectorStore
from support_rag.retrieval.retriever import Retriever

from support_rag.generation.answer_generator import AnswerGenerator
from support_rag.generation.answerability_checker import AnswerabilityChecker
from support_rag.generation.citation_validator import CitationValidator


class RAGPipeline:
    def __init__(
        self,
        embedding_model=None,
        vector_store=None,
        answer_generator=None,
        answerability_checker=None,
        citation_validator=None,
        document_registry=None
    ):
        self.embedding_model = embedding_model or EmbeddingModel()
        self.vector_store = vector_store or VectorStore()

        self.document_registry = (
            document_registry or DocumentRegistry()
        )

        self.retriever = Retriever(
            embedding_model=self.embedding_model,
            vector_store=self.vector_store,
            document_registry=self.document_registry
        )

        self.answer_generator = answer_generator or AnswerGenerator()

        self.answerability_checker = (
            answerability_checker or AnswerabilityChecker()
        )

        self.citation_validator = (
            citation_validator or CitationValidator()
        )

    def ingest_pdf(self, pdf_path):
        pdf_path = Path(pdf_path)

        inspection = self.document_registry.inspect_document(
            pdf_path
        )

        status = inspection["status"]

        if status == "unchanged":
            return {
                "document": inspection["filename"],
                "document_id": inspection["document_id"],
                "version": inspection["version"],
                "chunks_created": 0,
                "status": "unchanged"
            }

        if status == "duplicate":
            return {
                "document": inspection["filename"],
                "document_id": inspection["document_id"],
                "duplicate_of": inspection["duplicate_of"],
                "chunks_created": 0,
                "status": "duplicate"
            }

        document_id = inspection["document_id"]
        version = inspection["version"]

        pages = extract_text_from_pdf(pdf_path)
        chunks = chunk_pages(pages)

        if not chunks:
            raise ValueError("No readable text found in the PDF.")

        for chunk in chunks:
            original_chunk_id = chunk["chunk_id"]

            chunk["chunk_id"] = (
                f"{document_id}_v{version}_{original_chunk_id}"
            )

            chunk["document_id"] = document_id
            chunk["version"] = version
            chunk["source"] = pdf_path.name

        document_texts = [
            chunk["text"] for chunk in chunks
        ]

        document_embeddings = self.embedding_model.embed_documents(
            document_texts
        )

        # Stage the new version in ChromaDB.
        # The previous version remains available during this step.
        try:
            self.vector_store.add_documents(
                chunks,
                document_embeddings
            )

        except Exception:
            # Remove any partially stored chunks from this version.
            try:
                self.vector_store.delete_document_version(
                    document_id,
                    version
                )
            except Exception as cleanup_error:
                raise RuntimeError(
                    "Vector storage failed and staged-vector cleanup "
                    "also failed. Manual recovery may be required."
                ) from cleanup_error

            raise

        # Commit the registry only after successful vector storage.
        try:
            registration = self.document_registry.commit_document(
                inspection
            )

        except Exception:
            # Registry commitment failed.
            # Preserve the previous version and remove staged vectors.
            try:
                self.vector_store.delete_document_version(
                    document_id,
                    version
                )
            except Exception as cleanup_error:
                raise RuntimeError(
                    "Registry commitment failed and staged-vector "
                    "cleanup also failed. Manual recovery may be required."
                ) from cleanup_error

            raise

        # The registry now points to the new version.
        # Remove the previous vectors after successful commitment.
        cleanup_pending = False

        if status == "updated":
            try:
                self.vector_store.delete_document_version(
                    document_id,
                    inspection["previous_version"]
                )
            except Exception:
                cleanup_pending = True

        return {
            "document": registration["filename"],
            "document_id": document_id,
            "version": version,
            "chunks_created": len(chunks),
            "status": (
                "success_cleanup_pending"
                if cleanup_pending
                else "success"
            )
        }

    def delete_document(self, document_id):
        deletion = self.document_registry.mark_document_deleting(
            document_id
        )

        if deletion["status"] == "not_found":
            return deletion

        # The document is now excluded from retrieval.
        # Delete all its stored vector versions.
        try:
            vector_deletion = self.vector_store.delete_document(
                document_id
            )

        except Exception as exc:
            return {
                "document_id": document_id,
                "filename": deletion["filename"],
                "status": "deletion_pending",
                "reason": (
                    "The document was excluded from retrieval, "
                    "but vector deletion failed."
                ),
                "error": str(exc)
            }

        # Remove the registry record only after vector deletion succeeds.
        try:
            registry_deletion = (
                self.document_registry.delete_document_record(
                    document_id
                )
            )

        except Exception as exc:
            return {
                "document_id": document_id,
                "filename": deletion["filename"],
                "chunks_deleted": vector_deletion["chunks_deleted"],
                "status": "deletion_pending",
                "reason": (
                    "Vectors were deleted, but registry cleanup failed. "
                    "Retry deletion to complete the operation."
                ),
                "error": str(exc)
            }

        return {
            "document_id": document_id,
            "filename": registry_deletion["filename"],
            "chunks_deleted": vector_deletion["chunks_deleted"],
            "status": "deleted"
        }

    def ask(self, question, top_k=3):
        if not question or not question.strip():
            raise ValueError("Question cannot be empty.")

        retrieved_chunks = self.retriever.retrieve(
            query=question,
            top_k=top_k
        )

        answerability = self.answerability_checker.check_answerability(
            question=question,
            retrieved_chunks=retrieved_chunks
        )

        citation_validation = None

        if answerability["status"] == "supported":
            generated_answer = self.answer_generator.generate_answer(
                question=question,
                retrieved_chunks=retrieved_chunks
            )

            citation_validation = self.citation_validator.validate(
                answer=generated_answer,
                retrieved_chunks=retrieved_chunks
            )

            if citation_validation["valid"]:
                answer = generated_answer
            else:
                answer = (
                    "I couldn't provide a verified answer because "
                    "the generated response contained invalid or "
                    "missing source citations."
                )

        elif answerability["status"] == "conflicting":
            answer = (
                "I found conflicting information in the available "
                "documents. "
                f"{answerability['explanation']} "
                "Please contact the support team to confirm which "
                "policy is currently applicable."
            )

        elif answerability["status"] == "contradicted":
            answer = (
                "The available documents indicate that "
                f"{answerability['explanation']}"
            )

        else:
            answer = (
                "I couldn't find sufficient information in the "
                "available documents to answer this question."
            )

        return {
            "question": question,
            "answer": answer,
            "sources": retrieved_chunks,
            "answerability": answerability,
            "citation_validation": citation_validation
        }
