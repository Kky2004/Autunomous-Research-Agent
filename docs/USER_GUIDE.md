# User Guide

## 1. Purpose
This guide explains how an end user will use the completed application.

## 2. Start the application
The backend and Streamlit frontend must both be running. See the Setup Guide.

## 3. Submit a research request
1. Open the Streamlit application in the browser.
2. Enter a clear research topic.
3. Choose a research depth:
   - **Basic:** short overview with fewer questions and sources.
   - **Medium:** balanced coverage.
   - **Deep:** broader coverage, subject to configured limits.
4. Select the maximum number of sources.
5. Select **Start Research**.

## 4. Read the result
The completed screen should show:
- Research title and executive summary.
- Main findings and analysis.
- Claim-check status and explanations.
- Limitations or missing evidence.
- Source list with titles and clickable URLs.

## 5. Understand claim-check labels
- **Supported:** retrieved evidence supports the claim.
- **Partially supported:** only part of the claim is supported.
- **Conflicting:** sources provide inconsistent evidence.
- **Unsupported:** the collected evidence does not establish the claim.
- **Not assessed:** the workflow did not evaluate the claim.

These labels describe the evidence collected in this run. They do not guarantee that the report is complete or objectively true.

## 6. Tips for better results
- Use a focused topic rather than a very broad phrase.
- Specify a date range, country, industry, or comparison when relevant.
- Open important source links and verify key details.
- Treat conflicting and unsupported claims cautiously.
- Run a follow-up research request when a question remains unanswered.

## 7. Known limitations
Some pages may be unavailable, outdated, blocked, or difficult to parse. Search providers may return incomplete results. LLM-generated summaries can omit nuance or misinterpret evidence. Always verify important claims against the original sources.
