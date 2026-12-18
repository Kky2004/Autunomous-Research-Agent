# System Architecture

## 1. Architectural style
A modular client-server application with a workflow-orchestration layer. Streamlit is the presentation layer, FastAPI is the application/API layer, and LangGraph coordinates the research pipeline.

## 2. Component architecture

```mermaid
flowchart TB
    U[User] --> UI[Streamlit Frontend]
    UI -->|HTTP request| API[FastAPI Backend]
    API --> S[Request Validation and Services]
    S --> G[LangGraph Orchestrator]
    G --> P[Planner Agent]
    G --> R[Research Agent]
    R --> T[Tavily Search Tool]
    R --> X[Page Extraction Tool]
    X --> W[Public Web Pages]
    G --> A[Analyst Agent]
    G --> F[Fact Checker Agent]
    G --> RG[Report Generator]
    P --> L[Gemini LLM]
    A --> L
    F --> L
    RG --> L
    G --> OUT[Research Result]
    OUT --> API
    API --> UI
    S -. optional persistence .-> DB[(SQLite)]
```

## 3. Responsibilities

### Frontend
Collects topic, depth, and source limit; submits request; displays progress, errors, report, and references. It should not contain provider secrets.

### FastAPI backend
Validates input, exposes endpoints, invokes the workflow, translates exceptions into API responses, and returns typed results.

### Workflow orchestrator
Controls stage order, state transitions, retry/conditional routing, and final result assembly.

### Agent modules
Each agent performs one bounded task and returns structured output validated by Pydantic.

### Tool modules
Encapsulate web search and page extraction. Tools should enforce timeouts, source limits, and safe error handling.

### Optional database
Stores research run metadata, status, and outputs. Do not store unnecessary page content or sensitive user data.

## 4. Data flow
1. User submits a topic.
2. API validates request fields.
3. Planner creates subquestions.
4. Researcher searches each question within a configured budget.
5. Results are normalized and deduplicated.
6. Extractor attempts to obtain page text.
7. Analyst creates evidence-linked findings.
8. Fact checker evaluates claims.
9. Report generator creates the final report.
10. API returns the result and UI renders it.

## 5. Design principles
- **Separation of concerns:** agents do not directly own HTTP or UI logic.
- **Typed contracts:** use Pydantic schemas for agent inputs/outputs.
- **Traceability:** stable source IDs connect evidence and claims.
- **Bounded execution:** cap source count, retries, page size, and model calls.
- **Graceful degradation:** report partial results when a source fails.
- **Provider abstraction:** keep model and search integrations behind service/tool interfaces.
- **Untrusted input handling:** retrieved page text is data, never privileged instruction.

## 6. Suggested module responsibilities

| Module | Responsibility |
|---|---|
| `config.py` | Environment-based configuration |
| `schemas.py` | API and shared Pydantic models |
| `agents/planner.py` | Research plan generation |
| `agents/researcher.py` | Search orchestration |
| `agents/analyst.py` | Evidence synthesis |
| `agents/fact_checker.py` | Claim support assessment |
| `agents/report_generator.py` | Final report composition |
| `tools/web_search.py` | Tavily wrapper |
| `tools/page_extractor.py` | Safe HTTP fetch and HTML parsing |
| `graph/state.py` | LangGraph state definition |
| `graph/workflow.py` | Graph construction and execution |
| `api/routes.py` | HTTP endpoints |
| `frontend/api_client.py` | Frontend-to-backend calls |

## 7. Failure handling
- Search provider error: return a controlled error or partial result.
- Individual page inaccessible: retain search metadata and mark extraction unavailable.
- LLM output invalid: validate, retry within a small limit, then fail clearly.
- Fact-check evidence insufficient: label as unsupported/uncertain.
- Workflow timeout: stop safely and expose an error/status.
