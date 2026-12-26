
import pytest

from support_rag.generation.answer_generator import AnswerGenerator


class MockLLMClient:
    def __init__(self):
        self.system_prompt = None
        self.user_prompt = None

    def generate_response(
        self,
        system_prompt,
        user_prompt,
        temperature=0.2,
        max_tokens=1024
    ):
        self.system_prompt = system_prompt
        self.user_prompt = user_prompt

        return (
            "The refund period is 14 days. "
            "[Source: sample.pdf, Page 1]"
        )


def test_generate_answer_from_retrieved_chunks():
    mock_llm = MockLLMClient()
    answer_generator = AnswerGenerator(llm_client=mock_llm)

    retrieved_chunks = [
        {
            "text": "Customers can request a refund within 14 days of purchase.",
            "page_number": 1,
            "source": "sample.pdf",
            "distance": 0.15
        }
    ]

    answer = answer_generator.generate_answer(
        question="What is the refund period?",
        retrieved_chunks=retrieved_chunks
    )

    print("\nGenerated answer:", answer)

    assert isinstance(answer, str)
    assert len(answer.strip()) > 0
    assert "14 days" in answer.lower()
    assert "[source: sample.pdf, page 1]" in answer.lower()

    # Verify that the source filename and page reach the LLM prompt.
    assert "[Source 1: sample.pdf, Page 1]" in mock_llm.user_prompt

    # Verify that the system prompt specifies the citation format.
    assert "[Source: sample.pdf, Page 1]" in mock_llm.system_prompt


def test_empty_question():
    answer_generator = AnswerGenerator.__new__(AnswerGenerator)

    with pytest.raises(ValueError):
        answer_generator.generate_answer(
            question="   ",
            retrieved_chunks=[]
        )
