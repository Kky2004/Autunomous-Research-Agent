# Risks, Limitations, and Mitigations

| Risk | Why it matters | Mitigation |
|---|---|---|
| Hallucinated statements | LLMs may generate claims not present in sources | Require source IDs, validate references, run claim checks, disclose uncertainty |
| Prompt injection in pages | Retrieved text may contain malicious instructions | Treat page text as untrusted data; isolate it from system instructions |
| Poor source quality | Search ranking does not guarantee credibility | Show source metadata, diversify sources, add quality signals later |
| Conflicting sources | Sources may disagree or use different definitions | Preserve disagreement and label conflicting evidence |
| Page access failures | Some sites block automated requests | Keep snippets/metadata and continue with accessible sources |
| Copyright concerns | Full-page content reuse may be inappropriate | Store only what is necessary, provide links, summarize rather than reproduce |
| API quota/cost | Multiple model and search calls can be expensive | Bound source count, token size, retries, and workflow depth |
| Slow workflow | Several network calls increase latency | Show progress, use timeouts, parallelize carefully in later versions |
| Stale information | Retrieved pages may be old | Record retrieval date and source publication date when available |
| Data leakage | Secrets or user input may appear in logs | Use environment variables, redact logs, restrict stored data |

## Important limitations
- The agent cannot guarantee exhaustive coverage of the web.
- A citation proves where information was retrieved, not that the source itself is correct.
- Claim labels are model-assisted assessments and require human review for high-stakes decisions.
- Search and extraction depend on external services and website availability.
- The application must not bypass authentication, paywalls, CAPTCHAs, or other access controls.
- Do not use the output as the sole basis for medical, legal, financial, or safety-critical decisions.
