
import pytest

from support_rag.generation.answerability_checker import AnswerabilityChecker


class MockLLMClient:
    def __init__(self, response):
        self.response = response
        self.last_kwargs = None

    def generate_response(self, **kwargs):
        self.last_kwargs = kwargs
        return self.response


def create_checker(response):
    mock_client = MockLLMClient(response)
    return AnswerabilityChecker(llm_client=mock_client)


def create_retrieved_chunks():
    return [
        {
            "text": "Customers can request a refund within 14 days of purchase.",
            "page_number": 1,
            "distance": 0.13,
            "source": "sample.pdf"
        }
    ]


def test_supported_answer():
    checker = create_checker(
        '{"status": "supported", '
        '"explanation": "The document specifies a 14-day refund period."}'
    )

    result = checker.check_answerability(
        question="What is the refund period?",
        retrieved_chunks=create_retrieved_chunks()
    )

    assert result["status"] == "supported"
    assert "14-day" in result["explanation"]


def test_contradicted_answer():
    checker = create_checker(
        '{"status": "contradicted", '
        '"explanation": "The document states support operates Monday through Friday."}'
    )

    retrieved_chunks = [
        {
            "text": "Our customer support team operates from 9 AM to 5 PM, Monday through Friday.",
            "page_number": 2,
            "distance": 0.17,
            "source": "support.pdf"
        }
    ]

    result = checker.check_answerability(
        question="Is support available on Sundays?",
        retrieved_chunks=retrieved_chunks
    )

    assert result["status"] == "contradicted"


def test_insufficient_answer():
    checker = create_checker(
        '{"status": "insufficient", '
        '"explanation": "The document does not mention PayPal."}'
    )

    retrieved_chunks = [
        {
            "text": "Customers can pay using Visa, Mastercard, and bank transfers.",
            "page_number": 4,
            "distance": 0.15,
            "source": "payments.pdf"
        }
    ]

    result = checker.check_answerability(
        question="Can I pay using PayPal?",
        retrieved_chunks=retrieved_chunks
    )

    assert result["status"] == "insufficient"


def test_conflicting_answers():
    mock_client = MockLLMClient(
        '{"status": "conflicting", '
        '"explanation": "sample.pdf, Page 1 states 21 days, '
        'while sample 2.pdf, Page 1 states 14 days."}'
    )

    checker = AnswerabilityChecker(llm_client=mock_client)

    retrieved_chunks = [
        {
            "text": "Customers can request a refund within 21 days of purchase.",
            "page_number": 1,
            "distance": 0.16,
            "source": "sample.pdf"
        },
        {
            "text": "Customers can request a refund within 14 days of purchase.",
            "page_number": 1,
            "distance": 0.16,
            "source": "sample 2.pdf"
        }
    ]

    result = checker.check_answerability(
        question="What is the refund period?",
        retrieved_chunks=retrieved_chunks
    )

    assert result["status"] == "conflicting"
    assert "21 days" in result["explanation"]
    assert "14 days" in result["explanation"]

    user_prompt = mock_client.last_kwargs["user_prompt"]

    assert "sample.pdf" in user_prompt
    assert "sample 2.pdf" in user_prompt


def test_json_inside_markdown_code_fence():
    checker = create_checker(
        '```json\n'
        '{"status": "supported", '
        '"explanation": "The document specifies a 14-day refund period."}'
        '\n```'
    )

    result = checker.check_answerability(
        question="What is the refund period?",
        retrieved_chunks=create_retrieved_chunks()
    )

    assert result["status"] == "supported"


def test_json_surrounded_by_explanatory_text():
    checker = create_checker(
        'Here is my assessment:\n'
        '{"status": "supported", '
        '"explanation": "The document specifies a 14-day refund period."}'
        '\nThis assessment is based only on the supplied context.'
    )

    result = checker.check_answerability(
        question="What is the refund period?",
        retrieved_chunks=create_retrieved_chunks()
    )

    assert result["status"] == "supported"


def test_strict_json_schema_is_requested():
    mock_client = MockLLMClient(
        '{"status": "supported", '
        '"explanation": "The document specifies a 14-day refund period."}'
    )

    checker = AnswerabilityChecker(llm_client=mock_client)

    checker.check_answerability(
        question="What is the refund period?",
        retrieved_chunks=create_retrieved_chunks()
    )

    response_format = mock_client.last_kwargs["response_format"]
    json_schema = response_format["json_schema"]

    assert response_format["type"] == "json_schema"
    assert json_schema["strict"] is True
    assert json_schema["schema"]["required"] == [
        "status",
        "explanation"
    ]
    assert json_schema["schema"]["additionalProperties"] is False
    assert "conflicting" in (
        json_schema["schema"]["properties"]["status"]["enum"]
    )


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
    checker = create_checker("This is not JSON.")

    with pytest.raises(ValueError, match="invalid JSON"):
        checker.check_answerability(
            question="What is the refund period?",
            retrieved_chunks=create_retrieved_chunks()
        )


def test_invalid_status():
    checker = create_checker(
        '{"status": "maybe", "explanation": "Uncertain."}'
    )

    with pytest.raises(ValueError, match="invalid status"):
        checker.check_answerability(
            question="What is the refund period?",
            retrieved_chunks=create_retrieved_chunks()
        )


def test_empty_explanation():
    checker = create_checker(
        '{"status": "supported", "explanation": "   "}'
    )

    with pytest.raises(ValueError, match="cannot be empty"):
        checker.check_answerability(
            question="What is the refund period?",
            retrieved_chunks=create_retrieved_chunks()
        )


def test_non_string_response():
    checker = create_checker(None)

    with pytest.raises(ValueError, match="invalid JSON"):
        checker.check_answerability(
            question="What is the refund period?",
            retrieved_chunks=create_retrieved_chunks()
        )
