
import pytest

from evaluation.metrics import (
    calculate_recall,
    calculate_reciprocal_rank,
    calculate_metrics
)


def test_recall_at_1_success():
    results = [
        {"page_number": 1},
        {"page_number": 2},
        {"page_number": 3}
    ]

    assert calculate_recall(results, [1], k=1) == 1


def test_recall_at_1_failure():
    results = [
        {"page_number": 2},
        {"page_number": 1},
        {"page_number": 3}
    ]

    assert calculate_recall(results, [1], k=1) == 0


def test_recall_at_3_success():
    results = [
        {"page_number": 2},
        {"page_number": 3},
        {"page_number": 1}
    ]

    assert calculate_recall(results, [1], k=3) == 1


def test_reciprocal_rank():
    results = [
        {"page_number": 2},
        {"page_number": 3},
        {"page_number": 1}
    ]

    assert calculate_reciprocal_rank(results, [1]) == pytest.approx(1 / 3)


def test_reciprocal_rank_when_not_found():
    results = [
        {"page_number": 2},
        {"page_number": 3}
    ]

    assert calculate_reciprocal_rank(results, [1]) == 0.0


def test_calculate_aggregate_metrics():
    evaluation_results = [
        {
            "expected_pages": [1],
            "results": [
                {"page_number": 1},
                {"page_number": 2},
                {"page_number": 3}
            ]
        },
        {
            "expected_pages": [2],
            "results": [
                {"page_number": 1},
                {"page_number": 2},
                {"page_number": 3}
            ]
        }
    ]

    metrics = calculate_metrics(evaluation_results)

    assert metrics["total_questions"] == 2
    assert metrics["recall_at_1"] == 0.5
    assert metrics["recall_at_3"] == 1.0
    assert metrics["mrr"] == 0.75


def test_invalid_k():
    with pytest.raises(ValueError):
        calculate_recall([], [1], k=0)


def test_empty_expected_pages():
    with pytest.raises(ValueError):
        calculate_reciprocal_rank([], [])


def test_empty_evaluation_results():
    with pytest.raises(ValueError):
        calculate_metrics([])
