"""Stand-ins for Gemini, Tavily and the web. No test makes a real request."""

from backend.app.config import Settings
from backend.app.graph.workflow import Services
from backend.app.schemas import (
    AnalysisDraft,
    CheckDraft,
    EvidenceDraft,
    FactCheckDraft,
    FindingDraft,
    PlanDraft,
)
from backend.app.tools.web_search import SearchResult

PAGE_TEXT = (
    "Generative AI can draft clinical notes and reduce paperwork for doctors. "
    "Hospitals report that review by a clinician is still required before notes are filed. "
    "Models sometimes invent facts, which creates a safety risk for patients."
)
REAL_EXCERPT = "Generative AI can draft clinical notes"


def finding(statement, source_id="S1", excerpt=REAL_EXCERPT, question=1):
    return FindingDraft(
        question_number=question,
        statement=statement,
        evidence=[EvidenceDraft(source_id=source_id, excerpt=excerpt)],
    )


class FakeLLM:
    def __init__(self, findings=None, statuses=None):
        self.findings = findings or [finding("Generative AI can draft clinical notes.")]
        self.statuses = statuses or {}
        self.calls = []
        self.prompts = []

    def generate_json(self, system, prompt, schema, check=None):
        self.calls.append(schema)
        self.prompts.append((system, prompt))
        if schema is PlanDraft:
            result = PlanDraft(questions=[f"Question {i} about AI in healthcare?" for i in range(1, 9)])
        elif schema is AnalysisDraft:
            result = AnalysisDraft(findings=self.findings)
        else:
            result = FactCheckDraft(
                checks=[
                    CheckDraft(
                        claim_id=f"C{i}",
                        status=self.statuses.get(f"C{i}", "supported"),
                        explanation="Checker note.",
                    )
                    for i in range(1, len(self.findings) + 1)
                ]
            )
        if check:
            check(result)
        return result


class FakeSearch:
    def __init__(self, urls=("https://example.com/a", "https://example.org/b"), snippet="A short search snippet about the topic. " * 3):
        self.urls = urls
        self.snippet = snippet
        self.queries = []

    def search(self, query, max_results):
        self.queries.append(query)
        return [SearchResult(f"Page {i}", url, self.snippet) for i, url in enumerate(self.urls, 1)]


class FakeExtractor:
    def __init__(self, text=PAGE_TEXT, status="success"):
        self.text = text
        self.status = status

    def extract_all(self, sources):
        content = self.text if self.status == "success" else ""
        return [
            s.model_copy(update={"extraction_status": self.status, "content": content})
            for s in sources
        ]


def services(llm=None, search=None, extractor=None) -> Services:
    return Services(llm or FakeLLM(), search or FakeSearch(), extractor or FakeExtractor(), Settings())
