# Demo and Evaluation Checklist

## 1. Suggested demo scenario
Topic: **Applications, benefits, risks, and limitations of generative AI in healthcare**

This topic is broad enough to demonstrate planning, search, synthesis, evidence checking, and report generation. Use it only as a demonstration topic; verify all generated output against the linked sources.

## 2. Demo sequence
1. Introduce the problem of manual research and unsupported AI answers.
2. Show the project architecture.
3. Enter the topic in Streamlit.
4. Select medium depth and a reasonable source limit.
5. Show the research plan.
6. Show collected sources and extraction statuses.
7. Show evidence-linked findings.
8. Show claim-check labels and any conflicts.
9. Open the generated report and source links.
10. Explain one limitation and one future improvement.

## 3. Questions an evaluator may ask
**Why use LangGraph?**  
It provides explicit workflow state and controlled transitions between research stages. A simple sequential implementation could be used first; graph orchestration becomes useful as branching and retries are added.

**Why use FastAPI and Streamlit together?**  
FastAPI provides a reusable backend API, while Streamlit enables rapid development of a research-focused interface.

**Why use retrieval instead of asking the LLM directly?**  
Retrieval grounds analysis in current source material and provides references that users can inspect.

**How do you reduce hallucinations?**  
Use structured outputs, source IDs, evidence-linked findings, a claim-check stage, schema validation, and visible uncertainty. These controls reduce risk but do not eliminate hallucinations.

**What happens if a webpage cannot be accessed?**  
The system records the failure and can continue using available search metadata or other successfully extracted sources.

**How do you evaluate quality?**  
Use a manually reviewed set of research topics and measure source relevance, citation coverage, claim-support precision, completeness, latency, and cost.

**What is the main limitation?**  
The quality of the report depends on search coverage, source quality, extraction success, and model interpretation. Human verification remains important.

## 4. Before presenting
- [ ] Run the app from a clean terminal.
- [ ] Confirm API keys are not visible in screenshots or logs.
- [ ] Test the demo topic in advance.
- [ ] Check that all displayed source URLs open.
- [ ] Prepare one example of a partially supported or conflicting claim.
- [ ] Be ready to explain the actual implementation, not only the planned architecture.
- [ ] Do not claim PDF export, memory, background jobs, or iterative research unless implemented.
