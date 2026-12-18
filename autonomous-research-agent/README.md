# Autonomous AI Web Research Agent

Give it a topic. It plans research questions, searches the web, reads the pages, writes findings with
quoted evidence, checks each claim and builds a report with references.

The main idea is **grounding**: a finding is only trusted if code can find its quoted excerpt inside
the source it cites.

## Architecture

```mermaid
flowchart TD
    U[User] --> UI[Streamlit UI]
    UI -->|POST /research/stream| API[FastAPI]
    API --> G[LangGraph workflow]
    G --> P[1. Planner - LLM]
    P --> S[2. Search - Tavily]
    S --> X[3. Extract - safe page fetcher]
    X -->|usable sources| A[4. Analyst - LLM]
    X -->|none| R
    A -->|findings| F[5. Fact checker - LLM]
    A -->|none| R
    F --> R[6. Report - code only]
    A -.excerpt check.-> V{{Grounding rules - code}}
    F -.excerpt check and downgrades.-> V
    R --> API
    API -->|stage events, then result| UI
```

## Setup (Windows PowerShell)

You need Python 3.11, a [Gemini API key](https://aistudio.google.com/apikey) and a
[Tavily API key](https://app.tavily.com/).

```powershell
cd autonomous-research-agent
py -3.11 -m venv venv
Set-ExecutionPolicy -Scope Process Bypass
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env        # put your two keys here, save, close
```

Never share or commit `.env`.

## Run

Terminal 1 (backend):

```powershell
.\venv\Scripts\Activate.ps1
uvicorn backend.app.main:app --reload
```

Terminal 2 (UI):

```powershell
.\venv\Scripts\Activate.ps1
streamlit run frontend/streamlit_app.py
```

Streamlit may ask for an email on first start; press Enter to skip.
UI: http://localhost:8501. API docs: http://127.0.0.1:8000/docs.

One real run of the demo topic without the UI (writes `docs/SAMPLE_REPORT.md`):

```powershell
python scripts/real_run.py
```

## Tests

```powershell
pytest -q
```

All external services are faked and the tests refuse network connections. GitHub Actions
(`.github/workflows/ci.yml`) runs the same command on Linux and Windows.

## API

| Method and path | Body | Returns |
|---|---|---|
| `GET /health` | none | `{"status": "ok"}` |
| `POST /research` | `query` (3-500), `depth` (basic/medium/deep), `max_sources` (3-15) | Full result |
| `POST /research/stream` | same | One JSON object per line: `stage` events, then `result` or `error` |

Errors: 422 invalid input, 500 missing configuration or unexpected error, 502 provider failure or
quota, 504 timeout.

## Project structure

```text
backend/app/
  main.py, config.py, schemas.py
  api/routes.py
  agents/    planner, researcher, analyst, fact_checker, report_generator
  graph/     state, workflow
  tools/     web_search, page_extractor
  services/  llm, errors
  utils/     grounding, text, urls, prompting
frontend/    streamlit_app.py, api_client.py, components/render.py
scripts/     real_run.py
tests/
docs/
```

A file-by-file walkthrough and viva questions are in [docs/EXPLAIN.md](docs/EXPLAIN.md). Changes from
the original specification are in [docs/DECISIONS.md](docs/DECISIONS.md).

## Limitations

- A verified excerpt proves the words are in the source, not that they support the claim or that the
  source is right. Support is judged by an LLM and can be wrong.
- The analyst and fact checker are the same model, so they can share mistakes.
- One search pass, no source-quality ranking. A weak website can be cited.
- Only the first part of each page is read (at most 6,000 characters, less with many sources).
- PDFs and pages that need JavaScript are not read. Some sites refuse robots.
- The page fetcher connects directly, so it does not work behind a mandatory HTTP proxy.
- Time limits are per step; a server that sends its headers extremely slowly can exceed the page limit.
- Free Gemini and Tavily quotas are limited. On Gemini's free tier Google may use your prompts to
  improve its products, so do not enter private information.
- Not for medical, legal, financial or safety decisions.

## Status

| Area | Status |
|---|---|
| FastAPI endpoints, LangGraph workflow | Built; tested with fake providers |
| Grounding rules and report generation | Built; automated tests |
| Page fetcher safety | Built; automated tests, plus a manual check against local servers |
| Streamlit UI, Markdown download | Built; tested with fake providers on Linux |
| Gemini and Tavily integration | Built to current SDKs; **not yet run with real keys** |
| Real end-to-end run, `SAMPLE_REPORT.md` | **Not done yet** |
| Running on Windows | **Not tested** (packages for Windows are available) |
| GitHub Actions | Written; **never run** |
| PDF export, history, background jobs, iterative search | Not built (out of scope) |
| Deployment | Not built |

## Documentation

[Proposal](docs/PROJECT_PROPOSAL.md) · [SRS](docs/SRS.md) · [Architecture](docs/ARCHITECTURE.md) ·
[Workflow](docs/AGENT_WORKFLOW.md) · [API](docs/API_SPECIFICATION.md) · [Data models](docs/DATA_MODELS.md) ·
[Setup](docs/SETUP_GUIDE.md) · [User guide](docs/USER_GUIDE.md) · [Testing](docs/TESTING_PLAN.md) ·
[Roadmap](docs/DEVELOPMENT_ROADMAP.md) · [Risks](docs/RISKS_AND_LIMITATIONS.md) ·
[Demo checklist](docs/DEMO_CHECKLIST.md)
