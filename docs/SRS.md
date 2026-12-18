# Software Requirements Specification (SRS)

**System:** Autonomous AI Web Research Agent  
**Version:** 1.0 — proposed specification

## 1. Purpose
This document defines the functional and non-functional requirements for the proposed application.

## 2. Product perspective
The application is a web-based research assistant with a Streamlit frontend, FastAPI backend, LangGraph workflow, external LLM provider, and web-search provider.

## 3. User classes
- **General user:** submits topics and reads reports.
- **Developer/maintainer:** configures providers, monitors errors, and updates the application.

## 4. Functional requirements

| ID | Requirement | Priority |
|---|---|---|
| FR-01 | The system shall accept a non-empty research topic. | Must |
| FR-02 | The system shall allow the user to choose research depth. | Should |
| FR-03 | The system shall allow a maximum source count within configured limits. | Must |
| FR-04 | The planner shall generate focused research questions. | Must |
| FR-05 | The researcher shall search the web for relevant sources. | Must |
| FR-06 | The system shall store source title, URL, snippet, and available content. | Must |
| FR-07 | The extractor shall handle inaccessible or malformed pages gracefully. | Must |
| FR-08 | The analyst shall produce findings grounded in retrieved evidence. | Must |
| FR-09 | The fact checker shall label claims by evidence status. | Must |
| FR-10 | The report generator shall produce a structured report. | Must |
| FR-11 | The report shall include source references for evidence-based findings. | Must |
| FR-12 | The UI shall display progress, errors, report, and sources. | Should |
| FR-13 | The API shall expose a health endpoint. | Must |
| FR-14 | The API shall return clear validation and processing errors. | Must |
| FR-15 | The system may save research history in SQLite. | Could |
| FR-16 | The system may export reports as Markdown or PDF. | Could |

## 5. Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-01 Reliability | A failure in one page extraction should not crash the entire research run. |
| NFR-02 Traceability | Each source-based finding should reference one or more source IDs. |
| NFR-03 Security | API keys must be stored outside source control. |
| NFR-04 Performance | Source count, timeouts, and model calls must be bounded by configuration. |
| NFR-05 Usability | A first-time user should be able to submit a topic without technical knowledge. |
| NFR-06 Maintainability | Agents, tools, API routes, and UI should be separated into modules. |
| NFR-07 Testability | Core logic should be testable with mocked external services. |
| NFR-08 Transparency | The application should disclose when evidence is missing, conflicting, or incomplete. |
| NFR-09 Compatibility | The project should run on a supported Python 3.11+ environment. |

## 6. Constraints and assumptions
- Internet access is required for web search and page retrieval.
- Provider API keys and quotas are required.
- Search results and page availability depend on third-party services.
- Some websites block automated retrieval or provide incomplete content.
- LLM output is probabilistic and must not be treated as inherently correct.
- The initial release is a prototype, not a guaranteed exhaustive research service.

## 7. External interfaces
- Streamlit UI communicates with FastAPI over HTTP.
- FastAPI invokes the LangGraph workflow.
- Search tool communicates with Tavily.
- LLM integration communicates with Gemini.
- Optional persistence uses SQLite.

## 8. Acceptance criteria
A release candidate is acceptable when a valid topic can pass through the complete workflow, produce a report with a source list, preserve source-to-finding links, handle partial failures, and pass the core automated tests.
