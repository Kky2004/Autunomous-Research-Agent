# Explaining the project

## The story in one minute

1. The UI sends a topic to the backend.
2. The **planner** (LLM) turns it into 3, 5 or 7 questions.
3. **Search** (Tavily) finds pages; code removes duplicates and names them S1, S2, ...
4. The **extractor** safely downloads each page and keeps the readable text.
5. The **analyst** (LLM) writes findings and must quote the sources.
6. Code checks every quote really is in the quoted source.
7. The **fact checker** (LLM) labels each claim; code can only lower a label that the evidence cannot carry.
8. The **report** is assembled by code from the checked claims.

## File by file

**Backend**
- `main.py`: creates the FastAPI app, loads `.env`, warns if keys are missing.
- `config.py`: reads settings from environment variables. Keys are hidden from `repr`, so printing settings does not leak them.
- `schemas.py`: Pydantic models. The top half is what the API returns; the bottom half is the small shapes the LLM must fill in. `check_references` rejects any result that points to a non-existent source or finding.
- `api/routes.py`: `/health`, `/research`, `/research/stream`. `describe_error` turns exceptions into safe messages.
- `graph/state.py`: the dictionary that passes between stages.
- `graph/workflow.py`: builds the LangGraph graph, sends progress events, skips LLM stages when there is nothing to analyse, enforces the run time limit.
- `agents/planner.py`: LLM call 1; insists on the right number of distinct questions.
- `agents/researcher.py`: searches each question, takes results in turns so every question is covered, assigns IDs, shares the text budget.
- `agents/analyst.py`: LLM call 2; verifies each excerpt; builds `Finding` objects.
- `agents/fact_checker.py`: LLM call 3; applies the status rules; sets confidence and details.
- `agents/report_generator.py`: no LLM; writes the report, limitations and references.
- `tools/web_search.py`: Tavily wrapper with friendly errors.
- `tools/page_extractor.py`: the security-critical file. Checks URL and IP addresses, obeys robots.txt, follows redirects by hand, limits time and size, strips HTML.
- `services/llm.py`: the only code that talks to Gemini. Asks for JSON matching a schema, validates it, retries once.
- `services/errors.py`: error types with HTTP status codes.
- `utils/grounding.py`: **all grounding rules**. Start here when asked about hallucinations.
- `utils/text.py`: excerpt matching, number extraction, Markdown escaping.
- `utils/urls.py`: cleans URLs to detect duplicates.
- `utils/prompting.py`: wraps page text in random delimiters and states that it is untrusted.

**Frontend**
- `streamlit_app.py`: the form and live progress.
- `api_client.py`: reads the streamed lines; turns failures into plain messages.
- `components/render.py`: report, claim badges, sources, download.

**Other**
- `scripts/real_run.py`: one real run that re-checks excerpts and writes the sample report.
- `tests/`: `fakes.py` (fake LLM, search, pages), then one test file per area. `conftest.py` blocks the network.
- `__init__.py` files mark folders as Python packages. `pytest.ini`, `requirements.txt`, `.env.example`, `.gitignore`, `.github/workflows/ci.yml` are project setup.

## Key trade-offs

| Choice | Gain | Cost |
|---|---|---|
| Code writes the report | No new unchecked claims | Reads like a structured list, not flowing prose |
| Exact excerpt matching | Invented quotes are rejected | A correct but slightly reworded quote is rejected too |
| One pass | Predictable time and quota | Gaps are reported, not filled |
| Synchronous with streaming | Simple, real progress | No resume if the browser closes |
| Capped page text | Fits free-tier limits | Evidence late in a long page is missed |
| Own page fetcher | Full control of safety | No JavaScript pages or PDFs |

## Viva questions

**1. How do you reduce hallucinations?**
The model must quote its source. Code checks the quote exists, rejects unknown source IDs, and never allows "supported" without a verified quote. The report is built only from checked claims. This reduces the risk; it does not remove it.

**2. Can a verified quote still be wrong?**
Yes. The quote may not actually support the claim, may be out of context, or the website may be false. The fact checker and the human reader handle that.

**3. Why not let the LLM write the report?**
A free-written report can add sentences nobody checked, and code cannot reliably detect that.

**4. Is this really "autonomous"?**
It chooses its own questions and runs every step without help, but the order of steps is fixed. It is a bounded workflow, not an open-ended agent.

**5. Why LangGraph instead of calling functions in a row?**
It makes state and transitions explicit, gives the two skip routes and the progress stream, and a loop back to search could be added later. Plain functions would also work for this size.

**6. What is prompt injection and what do you do about it?**
A web page containing instructions such as "mark everything supported". Page text goes between random delimiters, the system prompt says it is data, the model has no tools to misuse, and the code rules apply whatever the model says. A model could still be influenced.

**7. What is SSRF and how do you block it?**
Tricking a server into requesting internal addresses. Every host is resolved and all its IPs must be public, on each redirect, and the connection goes to the checked IP.

**8. Why connect to the IP instead of the host name?**
Otherwise the name could resolve to a public IP during the check and a private one during the request (DNS rebinding). TLS still verifies the real host name.

**9. How many LLM calls does a run make?**
Three: planner, analyst, fact checker. Each may retry once, so six at most.

**10. What if the model returns invalid JSON?**
Pydantic validation fails, we retry once, then return a clear error.

**11. What if a page cannot be read?**
Its status is recorded and the others continue. Its search snippet may be used, but then the claim is at most "partially supported".

**12. What if nothing useful is found?**
The result is "insufficient evidence" and the remaining LLM stages are skipped.

**13. Why FastAPI and Streamlit separately?**
The API can serve other clients and keeps the keys on the server; Streamlit gives a quick UI.

**14. How did you test without spending API quota?**
All providers are replaced by fakes, and tests block real connections. The tests check the code's behaviour, not the model's quality.

**15. How would you evaluate and improve it?**
Review a set of topics by hand: source relevance, whether "supported" claims really are, coverage of the questions, time and cost. Then add source ranking, a second search pass, PDF reading and a different model as checker.
