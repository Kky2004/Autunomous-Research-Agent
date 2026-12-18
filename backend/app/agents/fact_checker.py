"""Fact checker: label every claim (LLM call 3), then apply the code rules."""

from backend.app.schemas import ClaimAssessment, Evidence, FactCheckDraft, Finding, Source
from backend.app.utils.grounding import apply_status_rules, confidence_for, verify_evidence
from backend.app.utils.prompting import UNTRUSTED_RULE, format_sources

SYSTEM = f"""You are a strict fact checker. Judge each claim using only the sources given.
{UNTRUSTED_RULE}

For every claim return one check with its claim_id and a status:
- supported: the sources clearly establish the whole claim.
- partially_supported: only part of it is established, or it is overstated.
- conflicting: sources disagree about it. Include an excerpt for each side.
- unsupported: the sources do not establish it.
- not_assessed: you cannot judge it.
Give a one-sentence explanation and, as evidence, excerpts copied character for character from the
sources (8 to 35 words each). Actively look for sources that contradict or limit the claim."""


def check_claims(
    llm, findings: list[Finding], sources: list[Source], warnings: list[str]
) -> tuple[list[Finding], list[ClaimAssessment]]:
    claim_ids = {f"C{i}": finding for i, finding in enumerate(findings, start=1)}
    claims = "\n".join(f"{claim_id}: {f.statement}" for claim_id, f in claim_ids.items())
    draft = llm.generate_json(
        SYSTEM, f"Claims:\n{claims}\n\nSources:\n{format_sources(sources)}", FactCheckDraft
    )

    answers = {}
    for check in draft.checks:
        answers.setdefault(check.claim_id.strip().upper(), check)

    by_id = {s.source_id: s for s in sources}
    updated_findings, assessments = [], []
    for claim_id, finding in claim_ids.items():
        check = answers.get(claim_id)
        extra: list[Evidence] = []
        status, explanation = "not_assessed", "The fact checker returned no verdict for this claim."
        if check:
            status, explanation = check.status, " ".join(check.explanation.split())[:400]
            extra = verify_evidence(check.evidence, by_id, claim_id, warnings)

        evidence = list(finding.evidence)
        known = {(e.source_id, e.excerpt.casefold()) for e in evidence}
        evidence += [e for e in extra if (e.source_id, e.excerpt.casefold()) not in known]

        status, reason = apply_status_rules(status, finding.statement, evidence)
        source_ids = sorted({e.source_id for e in evidence}, key=lambda x: int(x[1:]))
        details = " ".join(f'{e.source_id} says: "{e.excerpt}".' for e in evidence)

        updated_findings.append(
            finding.model_copy(
                update={
                    "evidence": evidence,
                    "source_ids": source_ids,
                    "details": details,
                    "confidence": confidence_for(status, evidence),
                }
            )
        )
        assessments.append(
            ClaimAssessment(
                claim_id=claim_id,
                finding_id=finding.finding_id,
                claim=finding.statement,
                status=status,
                explanation=reason or explanation,
                source_ids=source_ids,
                evidence=evidence,
            )
        )
    return updated_findings, assessments
