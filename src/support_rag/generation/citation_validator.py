import re
import unicodedata


class CitationValidator:

    @staticmethod
    def _normalize_value(value):
        """
        Normalize Unicode punctuation and whitespace
        without changing the underlying source identity.
        """

        value = unicodedata.normalize("NFKC", str(value))

        normalized = []

        for character in value:
            if unicodedata.category(character) == "Pd":
                normalized.append("-")
            elif character == "\u2212":
                normalized.append("-")
            else:
                normalized.append(character)

        value = "".join(normalized)

        value = re.sub(r"\s+", " ", value)

        return value.strip().casefold()

    def validate(self, answer, retrieved_chunks):

        if not answer or not answer.strip():
            return {
                "valid": False,
                "reason": "Answer is empty.",
                "invalid_citations": []
            }

        citation_pattern = (
            r"\[Source:\s*([^,\]]+),\s*Page\s*(\d+)\]"
        )

        citations = re.findall(
            citation_pattern,
            answer,
            flags=re.IGNORECASE
        )

        if not citations:
            return {
                "valid": False,
                "reason": "No source citations found in the answer.",
                "invalid_citations": []
            }

        valid_sources = {
            (
                self._normalize_value(
                    chunk.get("source", "unknown")
                ),
                str(chunk["page_number"])
            )
            for chunk in retrieved_chunks
        }

        invalid_citations = []

        for source, page_number in citations:

            citation = (
                self._normalize_value(source),
                page_number
            )

            if citation not in valid_sources:
                invalid_citations.append({
                    "source": source.strip(),
                    "page_number": int(page_number)
                })

        if invalid_citations:
            return {
                "valid": False,
                "reason": "The answer contains unsupported citations.",
                "invalid_citations": invalid_citations
            }

        return {
            "valid": True,
            "reason": "All citations match retrieved sources.",
            "invalid_citations": []
        }