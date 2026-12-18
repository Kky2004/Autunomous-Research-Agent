# Development Roadmap

A suggested schedule for a first working MVP. Timing is an estimate and may change based on API setup, debugging, and learning.

| Phase | Tasks | Deliverable |
|---|---|---|
| 1. Foundation | Create repository, virtual environment, config, FastAPI health route, Streamlit shell | App skeleton |
| 2. LLM integration | Connect Gemini, define Pydantic schemas, validate structured output | Working model service |
| 3. Planning | Implement planner and research-question schema | Research plan |
| 4. Search | Integrate Tavily, normalize and deduplicate results | Source collection |
| 5. Extraction | Fetch accessible pages, parse text, handle failures | Clean source evidence |
| 6. Analysis | Generate evidence-linked findings | Findings list |
| 7. Verification | Assess claims against source evidence | Claim-check results |
| 8. Orchestration | Connect stages using LangGraph; generate final report | End-to-end workflow |
| 9. Quality | Add tests, error handling, limits, citation validation | Stable MVP |
| 10. Presentation | Improve UI, README, screenshots, sample output, demo | Portfolio-ready project |

## Recommended implementation order
Build and test one stage at a time. Do not start with a complex multi-agent graph before each individual component has a clear input/output contract.

## MVP completion checklist
- [ ] FastAPI health endpoint works.
- [ ] Streamlit can call FastAPI.
- [ ] Gemini adapter returns validated structured data.
- [ ] Planner produces research questions.
- [ ] Tavily search returns normalized sources.
- [ ] Extractor handles both successful and failed pages.
- [ ] Analyst creates findings with source IDs.
- [ ] Fact checker returns evidence status.
- [ ] Report includes valid references.
- [ ] LangGraph coordinates the complete flow.
- [ ] Automated tests pass.
- [ ] README and setup instructions are verified on a clean environment.
- [ ] Demo uses a real example and accurately describes limitations.

## Portfolio polish after MVP
Add a sample report, architecture diagram, short demo recording, screenshots, evaluation results, and a concise explanation of technical trade-offs. Only list features on a resume that have actually been implemented and tested.
