
import pytest

from support_rag.generation.answerability_checker import AnswerabilityChecker


class MockLLMClient:
    def __init__(self, response):
        self.response = response

    def generate_response(self, **kwargs):
        return self.response


def test_supported_answer():
    mock_client = MockLLMClient(
        '{"status": "supported", '
        '"explanation": "The document specifies a 14-day refund period."}'
    )

    checker = AnswerabilityChecker(llm_client=mock_client)

    retrieved_chunks = [
        {
            "text": "Customers can request a refund within 14 days of purchase.",
            "page_number": 1,
            "distance": 0.13
        }
    ]

    result = checker.check_answerability(
        question="What is the refund period?",
        retrieved_chunks=retrieved_chunks
    )

    assert result["status"] == "supported"
    assert "14-day" in result["explanation"]


def test_contradicted_answer():
    mock_client = MockLLMClient(
        '{"status": "contradicted", '
        '"explanation": "The document states support operates Monday through Friday."}'
    )

    checker = AnswerabilityChecker(llm_client=mock_client)

    retrieved_chunks = [
        {
            "text": "Our customer support team operates from 9 AM to 5 PM, Monday through Friday.",
            "page_number": 2,
            "distance": 0.17
        }
    ]

    result = checker.check_answerability(
        question="Is support available on Sundays?",
        retrieved_chunks=retrieved_chunks
    )

    assert result["status"] == "contradicted"


def test_insufficient_answer():
    mock_client = MockLLMClient(
        '{"status": "insufficient", '
        '"explanation": "The document does not mention PayPal."}'
    )

    checker = AnswerabilityChecker(llm_client=mock_client)

    retrieved_chunks = [
        {
            "text": "Customers can pay using Visa, Mastercard, and bank transfers.",
            "page_number": 4,
            "distance": 0.15
        }
    ]

    result = checker.check_answerability(
        question="Can I pay using PayPal?",
        retrieved_chunks=retrieved_chunks
    )

    assert result["status"] == "insufficient"


def test_empty_question():
    checker = AnswerabilityChecker.__new__(AnswerabilityChecker)

    with pytest.raises(ValueError):
        checker.check_answerability(
            question=" ",
            retrieved_chunks=[]
        )


def test_no_retrieved_chunks():
    checker = AnswerabilityChecker.__new__(AnswerabilityChecker)

    result = checker.check_answerability(
        question="What is the refund period?",
        retrieved_chunks=[]
    )

    assert result["status"] == "insufficient"


def test_invalid_json_response():
    mock_client = MockLLMClient("This is not JSON.")

    checker = AnswerabilityChecker(llm_client=mock_client)

    retrieved_chunks = [
        {
            "text": "Customers can request a refund within 14 days.",
            "page_number": 1,
            "distance": 0.13
        }
    ]

    with pytest.raises(ValueError, match="invalid JSON"):
        checker.check_answerability(
            question="What is the refund period?",
            retrieved_chunks=retrieved_chunks
        )


def test_invalid_status():
    mock_client = MockLLMClient(
        '{"status": "maybe", "explanation": "Uncertain."}'
    )

    checker = AnswerabilityChecker(llm_client=mock_client)

    retrieved_chunks = [
        {
            "text": "Customers can request a refund within 14 days.",
            "page_number": 1,
            "distance": 0.13
        }
    ]

    with pytest.raises(ValueError, match="invalid status"):
        checker.check_answerability(
            question="What is the refund period?",
            retrieved_chunks=retrieved_chunks
        )
