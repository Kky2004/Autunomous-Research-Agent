# Decisions and changes from the original documents

| # | Decision | Why |
|---|---|---|
| 1 | Report generator is plain code, so a run uses 3 LLM calls (limit 4). The docs show it using Gemini. | The only way to guarantee the report adds no unchecked claim. |
| 2 | Each of the 3 calls gets at most one retry (invalid output, 429, 500 or 503). SDK retries are switched off. | Keeps the worst case at 6 requests. 500/503 are as temporary as rate limits. |
| 3 | Default model `gemini-3.5-flash-lite`, read from `LLM_MODEL`. | Stable, free tier, structured output (checked in official docs, December 2026). |
| 4 | Dropped `langchain` and `langchain-google-genai`; use `google-genai` directly. `httpx` replaced by `httpx2`, which the SDK now uses. | Unused dependencies. |
| 5 | Added `protego` for robots.txt, and `urllib3`/`certifi` for the fetcher. | Python's built-in robots parser does not handle wildcard rules. |
| 6 | `max_sources` 3-15 (default 8); `query` 3-500; basic/medium/deep = 3/5/7 questions. | Required limits. |
| 7 | New `POST /research/stream` (newline-delimited JSON). | Real progress in the UI. |
| 8 | `Finding` and `ClaimAssessment` carry `evidence` (source ID, excerpt, from_snippet). `Source` has `extraction_note`. The response also has `plan`, `report_markdown`, `warnings`. | Traceability and display. |
| 9 | `details` and `confidence` are produced by code, not the model. | No unchecked model text; confidence is explainable. |
| 10 | Excerpt check ignores case, spacing and also quote/dash style; needs at least 4 words and 20 characters, at most 300. | Models change curly quotes; very short excerpts prove nothing. |
| 11 | Extra downgrades to "partially supported": a number in the claim is missing from the excerpts; only search snippets back it; "conflicting" without two verified passages. | Catches common hallucinations. |
| 12 | A page that cannot be read still contributes its search snippet as evidence. | Graceful degradation, clearly marked. |
| 13 | Report title and section headings come from the user's topic and the planner's questions. | The model writes no free report text. |
| 14 | Status `insufficient_evidence` when no claim is supported, partially supported or conflicting. | Never present an empty or unbacked report as complete. |
| 15 | Fetcher allows only ports 80/443, connects to the checked IP, and treats an unreadable robots.txt (401/403/5xx) as "do not fetch". | Safer defaults. |
| 16 | Added Markdown download. PDF export, SQLite history, background jobs and iterative search are not built. | Scope. |

`docs/SETUP_GUIDE.md` lists an older dependency set; follow `README.md` and `requirements.txt`.
