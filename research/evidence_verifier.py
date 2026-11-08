"""Conservative source-excerpt verification for Pmonio."""
import re

CITATION = re.compile(r"\[(S[1-9]\d*)\]")
CLAIM = re.compile(r"^- `([^`\r\n]{3,240})` \[(S[1-9]\d*)\]$")
MAX_CLAIMS = 8


def verify_answer(answer, sources):
    """Return (accepted, reason). Only verbatim excerpt lines qualify."""
    evidence = {
        source["id"]: source["excerpt"]
        for source in sources
    }

    if not isinstance(answer, str) or not answer.strip():
        return False, "Empty answer"

    lines = [line.strip() for line in answer.splitlines() if line.strip()]

    if not 1 <= len(lines) <= MAX_CLAIMS:
        return False, "Invalid claim count"

    seen = set()

    for line in lines:
        match = CLAIM.fullmatch(line)
        if not match:
            return False, "Claim is not an individually cited excerpt"

        excerpt, citation = match.groups()

        if citation not in evidence:
            return False, "Unknown citation"

        if excerpt in seen:
            return False, "Duplicate excerpt"

        seen.add(excerpt)

        # Exact source-line matching avoids accepting paraphrases,
        # altered numbers, or reversed conditions.
        source_lines = {
            item.strip()
            for item in evidence[citation].splitlines()
        }

        if excerpt not in source_lines:
            return False, "Excerpt not found in cited source"

    return True, "Verbatim excerpts verified"
