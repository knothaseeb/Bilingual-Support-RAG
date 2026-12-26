from support_rag.generation.citation_validator import CitationValidator


def test_valid_citation():
    validator = CitationValidator()

    answer = (
        "The refund period is 14 days. "
        "[Source: sample.pdf, Page 1]"
    )

    retrieved_chunks = [
        {
            "text": "Customers can request a refund within 14 days.",
            "source": "sample.pdf",
            "page_number": 1
        }
    ]

    result = validator.validate(answer, retrieved_chunks)

    assert result["valid"] is True
    assert result["invalid_citations"] == []


def test_invalid_filename():
    validator = CitationValidator()

    answer = "The refund period is 14 days. [Source: fake.pdf, Page 1]"

    retrieved_chunks = [
        {
            "text": "Customers can request a refund within 14 days.",
            "source": "sample.pdf",
            "page_number": 1
        }
    ]

    result = validator.validate(answer, retrieved_chunks)

    assert result["valid"] is False
    assert result["invalid_citations"][0]["source"] == "fake.pdf"


def test_invalid_page_number():
    validator = CitationValidator()

    answer = "The refund period is 14 days. [Source: sample.pdf, Page 5]"

    retrieved_chunks = [
        {
            "text": "Customers can request a refund within 14 days.",
            "source": "sample.pdf",
            "page_number": 1
        }
    ]

    result = validator.validate(answer, retrieved_chunks)

    assert result["valid"] is False
    assert result["invalid_citations"][0]["page_number"] == 5


def test_missing_citation():
    validator = CitationValidator()

    answer = "The refund period is 14 days."

    retrieved_chunks = [
        {
            "text": "Customers can request a refund within 14 days.",
            "source": "sample.pdf",
            "page_number": 1
        }
    ]

    result = validator.validate(answer, retrieved_chunks)

    assert result["valid"] is False
    assert result["reason"] == "No source citations found in the answer."


def test_empty_answer():
    validator = CitationValidator()

    result = validator.validate("   ", [])

    assert result["valid"] is False
    assert result["reason"] == "Answer is empty."


def test_multiple_citations():
    validator = CitationValidator()

    answer = (
        "Refunds are available within 14 days. "
        "[Source: refund.pdf, Page 1] "
        "[Source: policy.pdf, Page 3]"
    )

    retrieved_chunks = [
        {
            "text": "Refunds are available within 14 days.",
            "source": "refund.pdf",
            "page_number": 1
        },
        {
            "text": "Additional refund policy details.",
            "source": "policy.pdf",
            "page_number": 3
        }
    ]

    result = validator.validate(answer, retrieved_chunks)

    assert result["valid"] is True
    assert result["invalid_citations"] == []