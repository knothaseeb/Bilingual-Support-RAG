
import json
from collections import Counter
from pathlib import Path

from support_rag.ingestion.text_chunker import chunk_pages
from support_rag.retrieval.embedding_model import EmbeddingModel
from support_rag.retrieval.vector_store import VectorStore
from support_rag.retrieval.retriever import Retriever

from evaluation.metrics import calculate_metrics


PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATASET_PATH = PROJECT_ROOT / "evaluation" / "dataset.json"

UNSUPPORTED_DATASET_PATH = (
    PROJECT_ROOT / "evaluation" / "unsupported_questions.json"
)

DATABASE_PATH = (
    PROJECT_ROOT / "storage" / "evaluation_chroma_db"
)


def load_json_dataset(path):
    """Load and validate a JSON evaluation dataset."""
    with open(path, "r", encoding="utf-8-sig") as file:
        dataset = json.load(file)

    if not dataset.get("questions"):
        raise ValueError(
            f"Evaluation dataset contains no questions: {path.name}"
        )

    return dataset


def load_dataset():
    """Load the supported-question dataset."""
    dataset = load_json_dataset(DATASET_PATH)

    if not dataset.get("documents"):
        raise ValueError("Evaluation dataset contains no documents.")

    return dataset


def load_unsupported_dataset():
    """Load the unsupported-question dataset."""
    return load_json_dataset(UNSUPPORTED_DATASET_PATH)


def prepare_documents(dataset):
    """Convert evaluation document pages into vector-store chunks."""
    all_chunks = []
    next_chunk_id = 1

    for document in dataset["documents"]:
        chunks = chunk_pages(document["pages"])

        for chunk in chunks:
            chunk["chunk_id"] = next_chunk_id
            chunk["document_id"] = document["document_id"]
            chunk["source"] = document["source"]
            chunk["version"] = 1

            all_chunks.append(chunk)
            next_chunk_id += 1

    if not all_chunks:
        raise ValueError("No document chunks were generated.")

    return all_chunks


def create_clean_evaluation_store():
    """
    Recreate the dedicated evaluation collection.

    This only resets the evaluation database, not the application database.
    """
    vector_store = VectorStore(
        storage_path=str(DATABASE_PATH)
    )

    vector_store.client.delete_collection(
        name=vector_store.collection.name
    )

    return VectorStore(
        storage_path=str(DATABASE_PATH)
    )


def print_metrics(title, metrics):
    """Display retrieval metrics in a readable format."""
    print(f"\n{title}")
    print("-" * 45)

    print(f"Questions:  {metrics['total_questions']}")
    print(f"Recall@1:   {metrics['recall_at_1'] * 100:.2f}%")
    print(f"Recall@3:   {metrics['recall_at_3'] * 100:.2f}%")
    print(f"MRR:        {metrics['mrr']:.4f}")


def evaluate_supported_questions(dataset, retriever):
    """Measure retrieval quality for questions with known answers."""
    print("\nEvaluating supported questions...")

    evaluation_results = []

    for index, question_data in enumerate(
        dataset["questions"],
        start=1
    ):
        results = retriever.retrieve(
            question_data["question"],
            top_k=3
        )

        evaluation_results.append({
            "id": question_data["id"],
            "language": question_data["language"],
            "question": question_data["question"],
            "expected_pages": question_data["expected_pages"],
            "results": results
        })

        print(
            f"[{index}/{len(dataset['questions'])}] "
            f"{question_data['id']} completed"
        )

    overall_metrics = calculate_metrics(evaluation_results)

    print_metrics("SUPPORTED QUESTIONS - OVERALL", overall_metrics)

    for language in ("english", "roman_urdu"):
        language_results = [
            item
            for item in evaluation_results
            if item["language"] == language
        ]

        if language_results:
            language_metrics = calculate_metrics(language_results)

            print_metrics(
                f"SUPPORTED QUESTIONS - {language.upper()}",
                language_metrics
            )

    return evaluation_results


def evaluate_unsupported_questions(dataset, retriever):
    """
    Inspect retrieval results for unsupported questions.

    These observations do not determine whether the answerability
    checker correctly abstains.
    """
    print("\nUNSUPPORTED QUESTION RETRIEVAL OBSERVATIONS")
    print("=" * 65)

    print(f"Questions: {len(dataset['questions'])}")
    print(
        "Lower cosine distance means the retrieved text is "
        "closer to the question in embedding space."
    )

    category_counts = Counter()
    language_counts = Counter()

    for index, question_data in enumerate(
        dataset["questions"],
        start=1
    ):
        results = retriever.retrieve(
            question_data["question"],
            top_k=3
        )

        category = question_data["category"]
        language = question_data["language"]

        category_counts[category] += 1
        language_counts[language] += 1

        print("\n" + "-" * 65)
        print(
            f"[{index}/{len(dataset['questions'])}] "
            f"{question_data['id']}"
        )
        print(f"Language:  {language}")
        print(f"Category:  {category}")
        print(f"Question:  {question_data['question']}")

        if not results:
            print("Retrieved results: None")
            continue

        print("\nTop retrieved results:")

        for rank, result in enumerate(results, start=1):
            print(
                f"  Rank {rank} | "
                f"Page {result['page_number']} | "
                f"Distance: {result['distance']:.4f}"
            )

            text = result["text"].replace("\n", " ").strip()

            if len(text) > 180:
                text = text[:180] + "..."

            print(f"  Text: {text}")

    print("\nUNSUPPORTED DATASET SUMMARY")
    print("-" * 45)

    print("\nBy category:")
    for category, count in sorted(category_counts.items()):
        print(f"  {category}: {count}")

    print("\nBy language:")
    for language, count in sorted(language_counts.items()):
        print(f"  {language}: {count}")


def run_evaluation():
    """Run supported and unsupported retrieval evaluations."""
    print("\nBILINGUAL SUPPORT RAG - RETRIEVAL EVALUATION")
    print("=" * 55)

    dataset = load_dataset()
    unsupported_dataset = load_unsupported_dataset()

    print(f"\nSupported dataset: {dataset['dataset_name']}")
    print(f"Supported questions: {len(dataset['questions'])}")

    print(
        f"\nUnsupported dataset: "
        f"{unsupported_dataset['dataset_name']}"
    )
    print(
        f"Unsupported questions: "
        f"{len(unsupported_dataset['questions'])}"
    )

    print("\nPreparing evaluation documents...")

    chunks = prepare_documents(dataset)

    print(f"Generated chunks: {len(chunks)}")

    print("\nLoading multilingual embedding model...")

    embedding_model = EmbeddingModel()

    document_texts = [
        chunk["text"]
        for chunk in chunks
    ]

    print("Generating document embeddings...")

    embeddings = embedding_model.embed_documents(document_texts)

    print("\nCreating a clean evaluation vector database...")

    vector_store = create_clean_evaluation_store()

    vector_store.add_documents(chunks, embeddings)

    print(
        f"Evaluation documents stored: "
        f"{vector_store.collection.count()}"
    )

    retriever = Retriever(
        embedding_model=embedding_model,
        vector_store=vector_store
    )

    evaluate_supported_questions(dataset, retriever)

    evaluate_unsupported_questions(
        unsupported_dataset,
        retriever
    )

    print("\nEVALUATION COMPLETED")
    print("=" * 55)


if __name__ == "__main__":
    run_evaluation()
