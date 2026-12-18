"""Report generator: plain code, no LLM.

The report is assembled only from claims that went through the fact checker, so it
cannot contain a sentence about the topic that was never checked.
"""

from backend.app.schemas import (
    ClaimAssessment,
    Finding,
    ReportSection,
    ResearchPlan,
    ResearchReport,
    Source,
)
from backend.app.utils.grounding import usable_sources
from backend.app.utils.text import escape_markdown
from backend.app.utils.urls import markdown_url

LABELS = {
    "supported": "✅ Supported",
    "partially_supported": "🟡 Partially supported",
    "conflicting": "🟠 Conflicting",
    "unsupported": "❌ Unsupported",
    "not_assessed": "⚪ Not assessed",
}
BACKED = ("supported", "partially_supported", "conflicting")


def has_evidence(checks: list[ClaimAssessment]) -> bool:
    return any(c.status in BACKED for c in checks)


def _bullet(check: ClaimAssessment) -> str:
    refs = "".join(f" [{sid}]" for sid in check.source_ids)
    return f"- {escape_markdown(check.claim)} **({LABELS[check.status]})**{refs}"


def _limitations(
    plan: ResearchPlan,
    sources: list[Source],
    findings: list[Finding],
    checks: list[ClaimAssessment],
    warnings: list[str],
) -> list[str]:
    limitations = []
    unread = sum(1 for s in sources if s.extraction_status != "success")
    if unread:
        limitations.append(f"{unread} of {len(sources)} pages could not be read in full.")
    backed = {c.finding_id for c in checks if c.status in BACKED}
    answered = {f.question for f in findings if f.finding_id in backed}
    unanswered = [q for q in plan.questions if q not in answered]
    if unanswered:
        limitations.append("No evidence-backed finding for: " + " | ".join(unanswered))
    rejected = sum(1 for w in warnings if "rejected" in w)
    if rejected:
        limitations.append(f"{rejected} piece(s) of evidence from the model failed verification.")
    limitations.append(
        "Labels are model-assisted judgements about the pages collected in this run. A verified "
        "excerpt shows where text came from, not that the source is correct."
    )
    return limitations


def generate_report(
    plan: ResearchPlan,
    sources: list[Source],
    findings: list[Finding],
    checks: list[ClaimAssessment],
    warnings: list[str],
) -> ResearchReport:
    title = f"Research report: {plan.topic}"
    usable = len(usable_sources(sources))

    if not has_evidence(checks):
        return ResearchReport(
            title=title,
            executive_summary=(
                "Insufficient evidence: this run did not find source material that supports any "
                "finding, so no report was written. Try a more specific topic or more sources."
            ),
            limitations=_limitations(plan, sources, findings, checks, warnings),
        )

    question_of = {f.finding_id: f.question for f in findings}
    backed = [c for c in checks if c.status in BACKED]
    rest = [c for c in checks if c.status not in BACKED]
    counts = ", ".join(
        f"{sum(1 for c in checks if c.status == status)} {label.split(' ', 1)[1].lower()}"
        for status, label in LABELS.items()
        if any(c.status == status for c in checks)
    )

    # Headline claims: the best claim of each question, supported ones first.
    headline: dict[str, ClaimAssessment] = {}
    for check in sorted(backed, key=lambda c: BACKED.index(c.status)):
        headline.setdefault(question_of[check.finding_id], check)
    summary = (
        f"Claims checked: {len(checks)} ({counts}). Usable sources: {usable}.\n\n"
        + "\n".join(_bullet(c) for c in list(headline.values())[:4])
    )

    sections = [
        ReportSection(
            heading="Scope and method",
            content=(
                f"The topic was split into {len(plan.questions)} research questions. "
                f"Web sources collected in a single search pass: {len(sources)}. Every excerpt "
                "used as evidence was checked by code against the source text."
            ),
        )
    ]
    for question in [*plan.questions, "Other findings"]:
        group = [c for c in backed if question_of[c.finding_id] == question]
        if group:
            sections.append(
                ReportSection(
                    heading=escape_markdown(question),
                    content="\n".join(_bullet(c) for c in group),
                    finding_ids=[c.finding_id for c in group],
                )
            )
    if rest:
        sections.append(
            ReportSection(
                heading="Claims the evidence does not establish",
                content="Do not rely on these.\n\n" + "\n".join(_bullet(c) for c in rest),
                finding_ids=[c.finding_id for c in rest],
            )
        )

    cited = {sid for c in checks for sid in c.source_ids}
    return ResearchReport(
        title=title,
        executive_summary=summary,
        sections=sections,
        limitations=_limitations(plan, sources, findings, checks, warnings),
        source_ids=sorted(cited, key=lambda x: int(x[1:])),
    )


def to_markdown(report: ResearchReport, sources: list[Source]) -> str:
    lines = [f"# {escape_markdown(report.title)}", "", "## Executive summary", "", report.executive_summary]
    for section in report.sections:
        lines += ["", f"## {section.heading}", "", section.content]
    lines += ["", "## Limitations", ""] + [f"- {escape_markdown(x)}" for x in report.limitations]
    cited = [s for s in sources if s.source_id in report.source_ids]
    if cited:
        lines += ["", "## References", ""]
        for s in cited:
            note = "" if s.extraction_status == "success" else " (page not read; search snippet only)"
            lines.append(
                f"- **{s.source_id}** [{escape_markdown(s.title)}]({markdown_url(s.url)}), "
                f"retrieved {s.retrieved_at[:10]}{note}"
            )
    return "\n".join(lines) + "\n"
