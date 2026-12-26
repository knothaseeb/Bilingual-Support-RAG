import re


class CitationValidator:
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
                chunk.get("source", "unknown").strip(),
                str(chunk["page_number"])
            )
            for chunk in retrieved_chunks
        }

        invalid_citations = []

        for source, page_number in citations:
            citation = (
                source.strip(),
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