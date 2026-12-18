# API Specification

**Base URL (local):** `http://127.0.0.1:8000`  
**Interactive API docs:** `/docs` when the FastAPI application is running.

## 1. Health check

### `GET /health`
Checks whether the API process is responding.

Example response:
```json
{
  "status": "ok"
}
```

## 2. Start research

### `POST /research`
Submits a research topic and runs the MVP workflow.

Example request:
```json
{
  "query": "Applications of generative AI in healthcare",
  "max_sources": 8,
  "depth": "medium"
}
```

Field rules:
| Field | Type | Required | Rule |
|---|---|---|---|
| `query` | string | Yes | Trimmed, non-empty; apply a maximum length |
| `max_sources` | integer | No | Default 8; enforce a safe configured range |
| `depth` | string | No | `basic`, `medium`, or `deep`; default `medium` |

Illustrative response:
```json
{
  "research_id": "generated-run-id",
  "status": "completed",
  "query": "Applications of generative AI in healthcare",
  "report": {
    "title": "Applications of Generative AI in Healthcare",
    "executive_summary": "...",
    "sections": [],
    "limitations": []
  },
  "sources": [],
  "findings": [],
  "claim_checks": []
}
```

The response is illustrative. Actual fields should match the implemented Pydantic response schema.

## 3. Research status (future background-job design)

### `GET /research/{research_id}/status`
Returns the state of a research run, such as `queued`, `running`, `completed`, or `failed`.

### `GET /research/{research_id}`
Returns the stored result for a completed run.

These endpoints require background execution and persistence. They are not necessary for the first synchronous MVP.

## 4. Error responses
Use consistent HTTP status codes:
- `400` — invalid request or unsupported parameter.
- `422` — request schema validation failure (FastAPI default behavior may apply).
- `500` — unexpected internal error.
- `502` — upstream search/LLM provider failure, where appropriate.
- `504` — upstream or workflow timeout.

Example:
```json
{
  "detail": "Research provider is temporarily unavailable."
}
```

Do not expose API keys, stack traces, or internal secrets in public error messages.

## 5. API behavior
- Validate and bound user input.
- Apply request timeouts.
- Avoid logging secrets or full sensitive content.
- Return source URLs and stable source IDs.
- Clearly represent partial results and failed extraction.
- Keep synchronous processing for MVP; use background tasks and polling only when needed.
