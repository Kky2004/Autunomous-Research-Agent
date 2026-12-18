# Testing Plan

## 1. Objectives
Verify that input validation, search, extraction, evidence linking, claim checking, report generation, API behavior, and UI integration work reliably.

## 2. Test levels

### Unit tests
Test individual functions and modules with external services mocked:
- Request validation.
- URL normalization and duplicate removal.
- Search-result parsing.
- HTML text extraction.
- Source ID assignment.
- Evidence/source ID validation.
- Claim status validation.
- Report formatting.

### Integration tests
- FastAPI route invokes a mocked research workflow.
- Workflow passes state between stages.
- Search and LLM adapters return expected schemas.
- Partial page failures do not stop the entire run.

### End-to-end tests
- Submit a topic through the UI.
- Confirm API receives the request.
- Confirm the result displays report sections and sources.
- Confirm errors are shown clearly when providers fail.

## 3. Example test cases

| Test ID | Scenario | Expected result |
|---|---|---|
| TC-01 | Empty query | Request rejected with validation message |
| TC-02 | Valid topic | Workflow starts |
| TC-03 | Source limit above allowed maximum | Request rejected or safely bounded |
| TC-04 | Duplicate search URLs | Duplicate removed |
| TC-05 | One page times out | Other sources continue processing |
| TC-06 | No usable sources | Clear insufficient-evidence result |
| TC-07 | Finding references unknown source ID | Validation failure |
| TC-08 | Unsupported claim | Labeled unsupported |
| TC-09 | LLM returns malformed structure | Controlled retry or clear failure |
| TC-10 | Provider quota exceeded | Friendly upstream error |
| TC-11 | Health endpoint | Returns healthy status |
| TC-12 | API key absent | Startup/request error is clear and secret-safe |

## 4. Evaluation metrics
Track quality rather than relying only on whether the application runs:
- **Source relevance:** proportion of retrieved sources judged relevant.
- **Citation coverage:** proportion of evidence-based findings linked to valid sources.
- **Claim support precision:** proportion of claims labeled supported that reviewers agree are supported.
- **Completeness:** coverage of the generated research questions.
- **Extraction success rate:** proportion of candidate pages successfully extracted.
- **Latency and cost:** elapsed time and provider usage per research run.

Use a small manually reviewed benchmark of representative topics. Human review is necessary for meaningful quality evaluation.

## 5. Test commands
```powershell
pytest -q
```

Use mocked provider responses in routine automated tests so tests do not depend on live API quotas or network availability.
