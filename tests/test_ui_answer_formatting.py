
from ui.answer_formatting import customer_facing_answer


def test_removes_standard_source_citations():
    answer = (
        "The refund period is 21 days "
        "[Source: sample.pdf, Page 1]"
    )

    result = customer_facing_answer(answer)

    assert result == "The refund period is 21 days"


def test_removes_numbered_source_references():
    answer = (
        "Two policies disagree: 21 days "
        "(Source 1: sample.pdf, Page 1) and "
        "14 days (Source 2: sample 2.pdf, Page 1)."
    )

    result = customer_facing_answer(answer)

    assert "Source 1" not in result
    assert "Source 2" not in result
    assert "sample.pdf" not in result
    assert "sample 2.pdf" not in result
    assert "21 days" in result
    assert "14 days" in result


def test_replaces_filenames_in_conflict_explanation():
    answer = (
        "sample.pdf states refunds are available "
        "within 21 days, while sample 2.pdf states "
        "refunds are available within 14 days."
    )

    sources = [
        {"source": "sample.pdf"},
        {"source": "sample 2.pdf"}
    ]

    result = customer_facing_answer(answer, sources)

    assert "sample.pdf" not in result
    assert "sample 2.pdf" not in result
    assert "one document" in result
    assert "another document" in result
    assert "21 days" in result
    assert "14 days" in result


def test_repeated_filename_uses_same_generic_label():
    answer = (
        "sample.pdf states 21 days. "
        "Another section of sample.pdf states 21 days."
    )

    sources = [
        {"source": "sample.pdf"},
        {"source": "sample.pdf"}
    ]

    result = customer_facing_answer(answer, sources)

    assert result.count("one document") == 2
    assert "another document" not in result
    assert "sample.pdf" not in result


def test_handles_missing_sources():
    answer = "The support team is available from 9 AM to 5 PM."

    assert customer_facing_answer(answer) == answer


def test_handles_non_string_answer():
    assert customer_facing_answer(None) == ""
