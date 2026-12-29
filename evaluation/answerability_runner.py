
import json
from collections import Counter
from pathlib import Path

from support_rag.generation.answerability_checker import AnswerabilityChecker
from support_rag.retrieval.embedding_model import EmbeddingModel
from support_rag.retrieval.retriever import Retriever
from support_rag.retrieval.vector_store import VectorStore


PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATASET_PATH = (
    PROJECT_ROOT
    / "evaluation"
    / "unsupported_questions.json"
)

DATABASE_PATH = (
    PROJECT_ROOT
    / "storage"
    / "evaluation_chroma_db"
)


def load_dataset():
    """Load the answerability evaluation dataset."""
    with open(DATASET_PATH, "r", encoding="utf-8-sig") as file:
        dataset = json.load(file)

    if not dataset.get("questions"):
        raise ValueError("Unsupported evaluation dataset is empty.")

    return dataset


def calculate_accuracy(results):
    """Calculate classification accuracy."""
    if not results:
        return 0.0

    correct = sum(
        item["actual_status"] == item["expected_status"]
        for item in results
    )

    return correct / len(results)


def print_group_metrics(title, results):
    """Print accuracy for a group of evaluation questions."""
    accuracy = calculate_accuracy(results)

    correct = sum(
        item["actual_status"] == item["expected_status"]
        for item in results
    )

    print(f"\n{title}")
    print("-" * 45)
    print(f"Questions: {len(results)}")
    print(f"Correct:   {correct}")
    print(f"Accuracy:  {accuracy * 100:.2f}%")


def run_evaluation():
    """Evaluate the live answerability checker."""
    print("\nBILINGUAL SUPPORT RAG - ANSWERABILITY EVALUATION")
    print("=" * 60)

    dataset = load_dataset()
    questions = dataset["questions"]

    print(f"\nDataset: {dataset['dataset_name']}")
    print(f"Questions: {len(questions)}")

    print("\nLoading multilingual embedding model...")

    embedding_model = EmbeddingModel()

    print("\nConnecting to evaluation vector database...")

    vector_store = VectorStore(
        storage_path=str(DATABASE_PATH)
    )

    retriever = Retriever(
        embedding_model=embedding_model,
        vector_store=vector_store
    )

    if vector_store.collection.count() == 0:
        raise RuntimeError(
            "Evaluation vector database is empty. "
            "Run the retrieval evaluation first."
        )

    print("\nInitializing answerability checker...")

    checker = AnswerabilityChecker()

    evaluation_results = []

    print("\nRunning live Groq answerability checks...")
    print("Each question makes one API request.")

    for index, question_data in enumerate(
        questions,
        start=1
    ):
        question_id = question_data["id"]
        question = question_data["question"]

        print(
            f"\n[{index}/{len(questions)}] "
            f"Evaluating {question_id}..."
        )

        retrieved_chunks = retriever.retrieve(
            query=question,
            top_k=3
        )

        actual_result = checker.check_answerability(
            question=question,
            retrieved_chunks=retrieved_chunks
        )

        actual_status = actual_result["status"]
        expected_status = question_data["expected_status"]

        matched = actual_status == expected_status

        result = {
            "id": question_id,
            "language": question_data["language"],
            "category": question_data["category"],
            "question": question,
            "expected_status": expected_status,
            "actual_status": actual_status,
            "matched": matched,
            "explanation": actual_result["explanation"]
        }

        evaluation_results.append(result)

        print(f"Expected: {expected_status}")
        print(f"Actual:   {actual_status}")
        print(f"Result:   {'MATCH' if matched else 'MISMATCH'}")
        print(f"Explanation: {actual_result['explanation']}")

    print("\n" + "=" * 60)
    print("ANSWERABILITY EVALUATION SUMMARY")
    print("=" * 60)

    print_group_metrics(
        "OVERALL RESULTS",
        evaluation_results
    )

    for language in ("english", "roman_urdu"):
        language_results = [
            item
            for item in evaluation_results
            if item["language"] == language
        ]

        if language_results:
            print_group_metrics(
                f"{language.upper()} RESULTS",
                language_results
            )

    for category in sorted({
        item["category"]
        for item in evaluation_results
    }):
        category_results = [
            item
            for item in evaluation_results
            if item["category"] == category
        ]

        print_group_metrics(
            f"{category.upper()} RESULTS",
            category_results
        )

    mismatches = [
        item
        for item in evaluation_results
        if not item["matched"]
    ]

    print("\nCLASSIFICATION MISMATCHES")
    print("-" * 45)

    if not mismatches:
        print("No classification mismatches.")
    else:
        for item in mismatches:
            print(
                f"{item['id']}: "
                f"Expected {item['expected_status']}, "
                f"received {item['actual_status']}"
            )

    print("\nEVALUATION COMPLETED")
    print("=" * 60)


if __name__ == "__main__":
    run_evaluation()
