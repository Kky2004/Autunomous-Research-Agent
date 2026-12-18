"""Analyst: write findings with quoted evidence (LLM call 2), then verify the quotes in code."""

from backend.app.schemas import AnalysisDraft, Finding, Source
from backend.app.utils.grounding import verify_evidence
from backend.app.utils.prompting import UNTRUSTED_RULE, format_sources

MAX_FINDINGS = 15
MAX_STATEMENT_CHARS = 400

SYSTEM = f"""You are a careful research analyst. Use only the sources given, never your own knowledge.
{UNTRUSTED_RULE}

Return findings. For each finding:
- statement: one factual sentence in your own words that answers one research question.
- question_number: the number of that question.
- evidence: 1 to 3 items, each with a source_id and an excerpt copied character for character
  from that source's text (one passage, 8 to 35 words, under 250 characters, no "..." inside).
Rules: at most 3 findings per question and {MAX_FINDINGS} in total. Only state numbers that appear
in your excerpt. If sources disagree, report each position. If the sources do not answer a
question, write nothing for it."""


def analyse(
    llm, query: str, questions: list[str], sources: list[Source], warnings: list[str]
) -> list[Finding]:
    numbered = "\n".join(f"{i}. {q}" for i, q in enumerate(questions, start=1))
    prompt = (
        f"Topic: {query}\n\nResearch questions:\n{numbered}\n\n"
        f"Sources:\n{format_sources(sources)}"
    )
    draft = llm.generate_json(SYSTEM, prompt, AnalysisDraft)

    by_id = {s.source_id: s for s in sources}
    findings: list[Finding] = []
    seen: set[str] = set()
    for item in draft.findings:
        statement = " ".join(item.statement.split())[:MAX_STATEMENT_CHARS]
        if not statement or statement.casefold() in seen or len(findings) >= MAX_FINDINGS:
            continue
        seen.add(statement.casefold())
        finding_id = f"F{len(findings) + 1}"
        evidence = verify_evidence(item.evidence, by_id, finding_id, warnings)
        in_range = 1 <= item.question_number <= len(questions)
        findings.append(
            Finding(
                finding_id=finding_id,
                question=questions[item.question_number - 1] if in_range else "Other findings",
                statement=statement,
                evidence=evidence,
                source_ids=sorted({e.source_id for e in evidence}, key=lambda x: int(x[1:])),
            )
        )
    return findings
