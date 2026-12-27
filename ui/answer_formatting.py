
import re


def customer_facing_answer(answer, sources=None):
    if not isinstance(answer, str):
        return ""

    cleaned_answer = answer

    # Remove standard backend citation references.
    cleaned_answer = re.sub(
        r"\s*\[Source:\s*[^,\]]+,\s*Page\s*\d+\]",
        "",
        cleaned_answer,
        flags=re.IGNORECASE
    )

    # Remove numbered source references used in conflict explanations.
    cleaned_answer = re.sub(
        r"\s*\(?\s*Source\s+\d+:\s*[^,()]+,\s*Page\s*\d+\s*\)?",
        "",
        cleaned_answer,
        flags=re.IGNORECASE
    )

    # Replace actual source filenames wherever they appear in prose.
    labels = [
        "one document",
        "another document",
        "a further document"
    ]

    seen_filenames = set()
    document_index = 0

    for source in sources or []:
        if not isinstance(source, dict):
            continue

        filename = source.get("source")

        if not isinstance(filename, str) or not filename.strip():
            continue

        filename = filename.strip()
        normalized_filename = filename.casefold()

        if normalized_filename in seen_filenames:
            continue

        seen_filenames.add(normalized_filename)

        label = labels[
            min(document_index, len(labels) - 1)
        ]

        cleaned_answer = re.sub(
            re.escape(filename),
            label,
            cleaned_answer,
            flags=re.IGNORECASE
        )

        document_index += 1

    return cleaned_answer.strip()
