# Learner model v0.1

## State
A privacy-preserving learner state can represent: concept-specific evidence by recognition/execution/prediction/transfer/explanation/application/retention; domain-independent research capabilities (observation, comparison, classification, abstraction, spatial reasoning, hypothesis, controlled experiment, causal reasoning, revision, synthesis, metacognition); emerging interests and preferences; necessary prerequisites; evidence confidence; provenance and timestamps.

## Not a single score
Represent uncertainty explicitly. Insufficient evidence is different from low competence. Do not permanently label learning styles, intelligence or disability. Different contexts can produce different responses.

## Update rule (candidate)
Event ingest -> validate event and permission -> extract objective-linked evidence -> update per-dimension belief -> retain contradictions and missing information -> offer next candidate experiences. Start with simple interpretable rules; statistical models should be evaluated independently before deployment.

## Example (synthetic)
```json
{
  "learner_id": "pseudonymous-local-id",
  "concept_id": "math.quantity.small_sets",
  "dimensions": {
    "execution": {"state": "observed", "confidence": "medium"},
    "prediction": {"state": "unknown", "confidence": "none"},
    "transfer": {"state": "emerging", "confidence": "low"}
  },
  "evidence_refs": ["local-event-001"]
}
```

Use labels rather than fabricated probabilities until a calibrated assessment method exists. Profiles are editable with appropriate oversight, and records should support deletion and export.
