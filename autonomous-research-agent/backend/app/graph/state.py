"""The data that flows between workflow stages."""

from typing import TypedDict

from backend.app.schemas import (
    ClaimAssessment,
    Finding,
    ResearchPlan,
    ResearchReport,
    Source,
)


class ResearchState(TypedDict):
    query: str
    depth: str
    max_sources: int
    deadline: float
    plan: ResearchPlan
    research_questions: list[str]
    sources: list[Source]
    findings: list[Finding]
    claim_checks: list[ClaimAssessment]
    report: ResearchReport
    errors: list[str]  # non-fatal warnings collected along the way
