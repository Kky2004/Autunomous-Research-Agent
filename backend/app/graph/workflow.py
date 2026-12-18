"""LangGraph workflow: planner -> search -> extract -> analyst -> fact_checker -> report."""

import time
import uuid
from dataclasses import dataclass
from typing import Iterator

from langgraph.config import get_stream_writer
from langgraph.graph import END, START, StateGraph

from backend.app.agents import analyst, fact_checker, planner, report_generator, researcher
from backend.app.config import Settings
from backend.app.graph.state import ResearchState
from backend.app.schemas import ResearchRequest, ResearchResponse
from backend.app.services.errors import ProviderTimeoutError
from backend.app.services.llm import GeminiLLM
from backend.app.tools.page_extractor import PageExtractor
from backend.app.tools.web_search import TavilySearch
from backend.app.utils.grounding import usable_sources


@dataclass
class Services:
    """Everything that talks to the outside world, so tests can swap in fakes."""

    llm: object
    search: object
    extractor: object
    settings: Settings


def build_services(settings: Settings) -> Services:
    settings.require_keys()
    return Services(
        llm=GeminiLLM(
            api_key=settings.google_api_key,
            model=settings.llm_model,
            timeout_seconds=settings.llm_timeout_seconds,
            retry_delay_seconds=settings.llm_retry_delay_seconds,
            max_prompt_chars=settings.max_prompt_chars,
        ),
        search=TavilySearch(settings.tavily_api_key),
        extractor=PageExtractor(),
        settings=settings,
    )


def _progress(stage: str, status: str, message: str) -> None:
    get_stream_writer()({"type": "stage", "stage": stage, "status": status, "message": message})


def _check_time(state: ResearchState) -> None:
    if time.monotonic() > state["deadline"]:
        raise ProviderTimeoutError("The research run took too long and was stopped.")


def build_graph(services: Services):
    settings = services.settings

    def plan_node(state: ResearchState) -> dict:
        _progress("planner", "started", "Planning research questions")
        plan = planner.plan_research(services.llm, state["query"], state["depth"])
        _progress("planner", "done", f"{len(plan.questions)} research questions")
        return {"plan": plan, "research_questions": plan.questions}

    def search_node(state: ResearchState) -> dict:
        _check_time(state)
        _progress("search", "started", "Searching the web")
        warnings = list(state["errors"])
        sources = researcher.collect_sources(
            services.search, state["research_questions"], state["max_sources"], warnings
        )
        _progress("search", "done", f"{len(sources)} unique sources")
        return {"sources": sources, "errors": warnings}

    def extract_node(state: ResearchState) -> dict:
        _check_time(state)
        _progress("extract", "started", "Reading pages")
        sources = services.extractor.extract_all(state["sources"])
        sources = researcher.cap_content(
            sources, settings.max_chars_per_source, settings.max_total_source_chars
        )
        read = sum(1 for s in sources if s.extraction_status == "success")
        _progress("extract", "done", f"Read {read} of {len(sources)} pages")
        return {"sources": sources}

    def analyst_node(state: ResearchState) -> dict:
        _check_time(state)
        _progress("analyst", "started", "Analysing evidence")
        warnings = list(state["errors"])
        findings = analyst.analyse(
            services.llm,
            state["query"],
            state["research_questions"],
            usable_sources(state["sources"]),
            warnings,
        )
        _progress("analyst", "done", f"{len(findings)} findings")
        return {"findings": findings, "errors": warnings}

    def check_node(state: ResearchState) -> dict:
        _check_time(state)
        _progress("fact_checker", "started", "Checking claims")
        warnings = list(state["errors"])
        findings, checks = fact_checker.check_claims(
            services.llm, state["findings"], usable_sources(state["sources"]), warnings
        )
        supported = sum(1 for c in checks if c.status == "supported")
        _progress("fact_checker", "done", f"{supported} of {len(checks)} claims supported")
        return {"findings": findings, "claim_checks": checks, "errors": warnings}

    def report_node(state: ResearchState) -> dict:
        _progress("report", "started", "Writing the report")
        report = report_generator.generate_report(
            state["plan"],
            state["sources"],
            state["findings"],
            state["claim_checks"],
            state["errors"],
        )
        _progress("report", "done", "Report ready")
        return {"report": report}

    graph = StateGraph(ResearchState)
    graph.add_node("planner", plan_node)
    graph.add_node("search", search_node)
    graph.add_node("extract", extract_node)
    graph.add_node("analyst", analyst_node)
    graph.add_node("fact_checker", check_node)
    graph.add_node("write_report", report_node)  # a node name may not equal a state key

    graph.add_edge(START, "planner")
    graph.add_edge("planner", "search")
    graph.add_edge("search", "extract")
    # Without usable evidence there is nothing to analyse, so no more LLM calls.
    graph.add_conditional_edges(
        "extract",
        lambda s: "analyst" if usable_sources(s["sources"]) else "write_report",
        ["analyst", "write_report"],
    )
    graph.add_conditional_edges(
        "analyst",
        lambda s: "fact_checker" if s["findings"] else "write_report",
        ["fact_checker", "write_report"],
    )
    graph.add_edge("fact_checker", "write_report")
    graph.add_edge("write_report", END)
    return graph.compile()


def stream_research(services: Services, request: ResearchRequest) -> Iterator[dict]:
    """Yield stage events while the graph runs, then one result event."""
    state: ResearchState = {
        "query": request.query,
        "depth": request.depth,
        "max_sources": request.max_sources,
        "deadline": time.monotonic() + services.settings.run_timeout_seconds,
        "plan": None,
        "research_questions": [],
        "sources": [],
        "findings": [],
        "claim_checks": [],
        "report": None,
        "errors": [],
    }
    final = state
    for mode, data in build_graph(services).stream(state, stream_mode=["custom", "values"]):
        if mode == "custom":
            yield data
        else:
            final = data

    result = ResearchResponse(
        research_id=uuid.uuid4().hex,
        status=(
            "completed"
            if report_generator.has_evidence(final["claim_checks"])
            else "insufficient_evidence"
        ),
        query=request.query,
        plan=final["plan"],
        report=final["report"],
        report_markdown=report_generator.to_markdown(final["report"], final["sources"]),
        sources=final["sources"],
        findings=final["findings"],
        claim_checks=final["claim_checks"],
        warnings=final["errors"],
    )
    yield {"type": "result", "result": result.model_dump()}


def run_research(services: Services, request: ResearchRequest) -> ResearchResponse:
    for event in stream_research(services, request):
        if event["type"] == "result":
            return ResearchResponse.model_validate(event["result"])
    raise RuntimeError("Workflow ended without a result")
