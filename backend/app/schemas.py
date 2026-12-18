"""Pydantic models shared by the API, the workflow and the agents (see docs/DATA_MODELS.md)."""

from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, model_validator

Depth = Literal["basic", "medium", "deep"]
QUESTIONS_PER_DEPTH: dict[str, int] = {"basic": 3, "medium": 5, "deep": 7}

ExtractionStatus = Literal["success", "blocked", "timeout", "not_attempted", "failed"]
ClaimStatus = Literal[
    "supported", "partially_supported", "conflicting", "unsupported", "not_assessed"
]
Confidence = Literal["low", "medium", "high"]


class ResearchRequest(BaseModel):
    query: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=500)]
    max_sources: int = Field(default=8, ge=3, le=15)
    depth: Depth = "medium"


class ResearchPlan(BaseModel):
    topic: str
    questions: list[str]
    scope_notes: list[str] = []


class Source(BaseModel):
    source_id: str
    title: str
    url: str
    snippet: str = ""
    retrieved_at: str  # ISO 8601, UTC
    extraction_status: ExtractionStatus = "not_attempted"
    extraction_note: str = ""
    content: str = ""  # exactly the page text the model was shown (capped)

    def evidence_text(self) -> str:
        """Page text if we got it, otherwise the search-result snippet."""
        return self.content if self.extraction_status == "success" else self.snippet


class Evidence(BaseModel):
    source_id: str
    excerpt: str
    from_snippet: bool = False  # True when the page itself could not be read


class Finding(BaseModel):
    finding_id: str
    question: str
    statement: str
    details: str = ""
    source_ids: list[str] = []
    confidence: Confidence = "low"
    evidence: list[Evidence] = []  # only excerpts that passed the code check


class ClaimAssessment(BaseModel):
    claim_id: str
    finding_id: str
    claim: str
    status: ClaimStatus
    explanation: str = ""
    source_ids: list[str] = []
    evidence: list[Evidence] = []


class ReportSection(BaseModel):
    heading: str
    content: str
    finding_ids: list[str] = []


class ResearchReport(BaseModel):
    title: str
    executive_summary: str
    sections: list[ReportSection] = []
    limitations: list[str] = []
    source_ids: list[str] = []


class ResearchResponse(BaseModel):
    research_id: str
    status: Literal["completed", "insufficient_evidence"]
    query: str
    plan: ResearchPlan
    report: ResearchReport
    report_markdown: str
    sources: list[Source] = []
    findings: list[Finding] = []
    claim_checks: list[ClaimAssessment] = []
    warnings: list[str] = []

    @model_validator(mode="after")
    def check_references(self) -> "ResearchResponse":
        """Data integrity: nothing may point at a source or finding that does not exist."""
        source_ids = {s.source_id for s in self.sources}
        used = set(self.report.source_ids)
        for item in [*self.findings, *self.claim_checks]:
            used.update(item.source_ids)
            used.update(e.source_id for e in item.evidence)
        if used - source_ids:
            raise ValueError(f"Unknown source IDs: {sorted(used - source_ids)}")

        finding_ids = {f.finding_id for f in self.findings}
        referenced = {c.finding_id for c in self.claim_checks}
        for section in self.report.sections:
            referenced.update(section.finding_ids)
        if referenced - finding_ids:
            raise ValueError(f"Unknown finding IDs: {sorted(referenced - finding_ids)}")
        return self


# ---------------------------------------------------------------------------
# Shapes the LLM must return. They are deliberately small: the model never
# assigns IDs, never sets confidence and never writes the reference list.
# ---------------------------------------------------------------------------


class PlanDraft(BaseModel):
    questions: list[str]
    scope_notes: list[str] = []


class EvidenceDraft(BaseModel):
    source_id: str
    excerpt: str


class FindingDraft(BaseModel):
    question_number: int
    statement: str
    evidence: list[EvidenceDraft]


class AnalysisDraft(BaseModel):
    findings: list[FindingDraft]


class CheckDraft(BaseModel):
    claim_id: str
    status: ClaimStatus
    explanation: str
    evidence: list[EvidenceDraft] = []


class FactCheckDraft(BaseModel):
    checks: list[CheckDraft]
