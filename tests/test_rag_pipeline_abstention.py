from support_rag.rag_pipeline import RAGPipeline
from support_rag.generation.citation_validator import CitationValidator


class MockRetriever:
    def __init__(self, results):
        self.results = results

    def retrieve(self, query, top_k=3):
        return self.results


class MockAnswerabilityChecker:
    def __init__(self, status):
        self.status = status

    def check_answerability(self, question, retrieved_chunks):
        return {
            "status": self.status,
            "explanation": f"Test explanation for {self.status}."
        }


class MockAnswerGenerator:
    def __init__(self, answer=None):
        self.called = False
        self.answer = answer or (
            "The refund period is 14 days. "
            "[Source: sample.pdf, Page 1]"
        )

    def generate_answer(self, question, retrieved_chunks):
        self.called = True
        return self.answer


def create_test_pipeline(
    status,
    retrieved_chunks,
    generated_answer=None
):
    pipeline = RAGPipeline.__new__(RAGPipeline)

    pipeline.retriever = MockRetriever(retrieved_chunks)
    pipeline.answerability_checker = MockAnswerabilityChecker(status)
    pipeline.answer_generator = MockAnswerGenerator(generated_answer)
    pipeline.citation_validator = CitationValidator()

    return pipeline


def get_sample_chunks():
    return [
        {
            "text": "Customers can request a refund within 14 days.",
            "page_number": 1,
            "source": "sample.pdf",
            "distance": 0.13
        }
    ]


def test_supported_question_generates_answer():
    chunks = get_sample_chunks()

    pipeline = create_test_pipeline("supported", chunks)

    result = pipeline.ask("What is the refund period?")

    assert result["answerability"]["status"] == "supported"
    assert "14 days" in result["answer"]
    assert "[Source: sample.pdf, Page 1]" in result["answer"]
    assert result["citation_validation"]["valid"] is True
    assert pipeline.answer_generator.called is True


def test_contradicted_question_does_not_generate_answer():
    chunks = get_sample_chunks()

    pipeline = create_test_pipeline("contradicted", chunks)

    result = pipeline.ask("Can I get a refund after 30 days?")

    assert result["answerability"]["status"] == "contradicted"
    assert pipeline.answer_generator.called is False
    assert result["citation_validation"] is None


def test_insufficient_question_does_not_generate_answer():
    chunks = [
        {
            "text": "Customers can pay using Visa and Mastercard.",
            "page_number": 4,
            "source": "payment.pdf",
            "distance": 0.15
        }
    ]

    pipeline = create_test_pipeline("insufficient", chunks)

    result = pipeline.ask("Can I pay using PayPal?")

    assert result["answerability"]["status"] == "insufficient"
    assert pipeline.answer_generator.called is False
    assert result["citation_validation"] is None


def test_no_retrieved_chunks_does_not_generate_answer():
    pipeline = create_test_pipeline("insufficient", [])

    result = pipeline.ask("What is the refund period?")

    assert result["answerability"]["status"] == "insufficient"
    assert pipeline.answer_generator.called is False
    assert result["sources"] == []
    assert result["citation_validation"] is None


def test_invalid_filename_is_rejected():
    chunks = get_sample_chunks()

    pipeline = create_test_pipeline(
        "supported",
        chunks,
        generated_answer=(
            "The refund period is 14 days. "
            "[Source: fake.pdf, Page 1]"
        )
    )

    result = pipeline.ask("What is the refund period?")

    assert result["citation_validation"]["valid"] is False
    assert result["citation_validation"]["invalid_citations"][0]["source"] == "fake.pdf"
    assert "couldn't provide a verified answer" in result["answer"].lower()


def test_invalid_page_number_is_rejected():
    chunks = get_sample_chunks()

    pipeline = create_test_pipeline(
        "supported",
        chunks,
        generated_answer=(
            "The refund period is 14 days. "
            "[Source: sample.pdf, Page 5]"
        )
    )

    result = pipeline.ask("What is the refund period?")

    assert result["citation_validation"]["valid"] is False
    assert result["citation_validation"]["invalid_citations"][0]["page_number"] == 5
    assert "couldn't provide a verified answer" in result["answer"].lower()


def test_missing_citation_is_rejected():
    chunks = get_sample_chunks()

    pipeline = create_test_pipeline(
        "supported",
        chunks,
        generated_answer="The refund period is 14 days."
    )

    result = pipeline.ask("What is the refund period?")

    assert result["citation_validation"]["valid"] is False
    assert "no source citations found" in result["citation_validation"]["reason"].lower()
    assert "couldn't provide a verified answer" in result["answer"].lower()