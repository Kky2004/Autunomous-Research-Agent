"""Grounding rules. Everything here is plain code: the LLM cannot override it."""

import re
from backend.app.schemas import ClaimStatus, Confidence, Evidence, EvidenceDraft, Source
from backend.app.utils.text import clean_excerpt, excerpt_in_text, numbers_in

MIN_USABLE_CHARS = 80
MAX_EVIDENCE_PER_CLAIM = 4


def usable_sources(sources: list[Source]) -> list[Source]:
    return [s for s in sources if len(s.evidence_text().strip()) >= MIN_USABLE_CHARS]


def verify_evidence(
    drafts: list[EvidenceDraft], sources: dict[str, Source], label: str, warnings: list[str]
) -> list[Evidence]:
    """Keep only evidence whose source exists AND whose excerpt is really in that source."""
    verified: list[Evidence] = []
    seen = set()
    for draft in drafts:
        match = re.match(r"\s*\[?\s*(S\d+)\b", draft.source_id, re.IGNORECASE)
        source_id = match.group(1).upper() if match else draft.source_id.strip().upper()
        source = sources.get(source_id)
        if source is None:
            warnings.append(f"{label}: rejected unknown source ID '{source_id[:20]}'.")
            continue
        if not excerpt_in_text(draft.excerpt, source.evidence_text()):
            warnings.append(f"{label}: rejected an excerpt that could not be verified in {source_id}.")
            continue
        excerpt = clean_excerpt(draft.excerpt)
        if (source_id, excerpt.casefold()) not in seen:
            seen.add((source_id, excerpt.casefold()))
            verified.append(
                Evidence(
                    source_id=source_id,
                    excerpt=excerpt,
                    from_snippet=source.extraction_status != "success",
                )
            )
    return verified[:MAX_EVIDENCE_PER_CLAIM]


def apply_status_rules(
    status: ClaimStatus, statement: str, evidence: list[Evidence]
) -> tuple[ClaimStatus, str]:
    """Downgrade the model's label when the verified evidence cannot carry it.

    Returns (final status, reason). The reason is empty if nothing was changed.
    """
    if status in ("unsupported", "not_assessed"):
        return status, ""
    if not evidence:
        return "unsupported", "No excerpt for this claim could be verified in the sources."
    if status == "conflicting" and len(evidence) < 2:
        return "partially_supported", "The disagreeing passage could not be verified."
    if status == "supported":
        if all(e.from_snippet for e in evidence):
            return "partially_supported", "Only search snippets (not full pages) back this claim."
        missing = numbers_in(statement) - numbers_in(" ".join(e.excerpt for e in evidence))
        if missing:
            return (
                "partially_supported",
                f"The figure(s) {', '.join(sorted(missing))} do not appear in the verified excerpts.",
            )
    return status, ""


def confidence_for(status: ClaimStatus, evidence: list[Evidence]) -> Confidence:
    """A simple, explainable indicator. It is not a probability."""
    if status == "supported":
        return "high" if len({e.source_id for e in evidence}) >= 2 else "medium"
    if status == "partially_supported":
        return "medium" if len({e.source_id for e in evidence}) >= 2 else "low"
    return "low"
