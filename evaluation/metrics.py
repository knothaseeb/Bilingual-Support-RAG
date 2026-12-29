
def calculate_recall(results, expected_pages, k):
    """
    Calculate whether the correct page appears in the top k results.
    """
    if k <= 0:
        raise ValueError("k must be greater than zero.")

    if not expected_pages:
        raise ValueError("Expected pages cannot be empty.")

    retrieved_pages = [
        result["page_number"]
        for result in results[:k]
    ]

    return int(
        any(page in expected_pages for page in retrieved_pages)
    )


def calculate_reciprocal_rank(results, expected_pages):
    """
    Calculate the reciprocal rank of the first relevant result.
    """
    if not expected_pages:
        raise ValueError("Expected pages cannot be empty.")

    for rank, result in enumerate(results, start=1):
        if result["page_number"] in expected_pages:
            return 1 / rank

    return 0.0


def calculate_metrics(evaluation_results):
    """
    Calculate aggregate Recall@1, Recall@3 and MRR.
    """
    if not evaluation_results:
        raise ValueError("Evaluation results cannot be empty.")

    total = len(evaluation_results)

    recall_at_1 = sum(
        calculate_recall(
            item["results"],
            item["expected_pages"],
            k=1
        )
        for item in evaluation_results
    ) / total

    recall_at_3 = sum(
        calculate_recall(
            item["results"],
            item["expected_pages"],
            k=3
        )
        for item in evaluation_results
    ) / total

    mean_reciprocal_rank = sum(
        calculate_reciprocal_rank(
            item["results"],
            item["expected_pages"]
        )
        for item in evaluation_results
    ) / total

    return {
        "total_questions": total,
        "recall_at_1": round(recall_at_1, 4),
        "recall_at_3": round(recall_at_3, 4),
        "mrr": round(mean_reciprocal_rank, 4)
    }
