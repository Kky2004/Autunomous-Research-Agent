# Data Models and Contracts

This is the proposed logical data model. The final Python schemas may differ slightly, but source and claim traceability should be preserved.

## 1. Research request
```json
{
  "query": "Research topic",
  "max_sources": 8,
  "depth": "medium"
}
```

## 2. Research plan
```json
{
  "topic": "Research topic",
  "questions": [
    "What are the main use cases?",
    "What are the benefits and limitations?"
  ],
  "scope_notes": ["Focus on recent, publicly available sources"]
}
```

## 3. Source
```json
{
  "source_id": "S1",
  "title": "Example source title",
  "url": "https://example.com/article",
  "snippet": "Search-result summary",
  "retrieved_at": "ISO-8601 timestamp",
  "extraction_status": "success",
  "content": "Extracted page text, if available"
}
```

Recommended extraction statuses: `success`, `blocked`, `timeout`, `not_attempted`, `failed`.

## 4. Finding
```json
{
  "finding_id": "F1",
  "statement": "A concise evidence-based finding.",
  "details": "Supporting explanation.",
  "source_ids": ["S1", "S2"],
  "confidence": "medium"
}
```

Confidence is a qualitative indicator, not a statistical probability.

## 5. Claim assessment
```json
{
  "claim_id": "C1",
  "claim": "The claim being assessed.",
  "status": "partially_supported",
  "explanation": "The available evidence supports only part of the claim.",
  "source_ids": ["S1"]
}
```

## 6. Research report
```json
{
  "title": "Research report title",
  "executive_summary": "Short overview.",
  "sections": [
    {
      "heading": "Key findings",
      "content": "Evidence-based discussion.",
      "finding_ids": ["F1"]
    }
  ],
  "limitations": ["Some pages could not be accessed."],
  "source_ids": ["S1", "S2"]
}
```

## 7. Data integrity rules
- Every `source_id` referenced by a finding or claim assessment must exist in the current research run.
- Every report reference must resolve to a source record.
- URLs should be normalized before duplicate checks.
- Missing extracted content must be represented explicitly.
- Do not silently convert unsupported claims into supported findings.
- Use timestamps in ISO 8601 format and document the timezone convention.
