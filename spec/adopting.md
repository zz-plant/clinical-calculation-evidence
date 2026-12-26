# Adopting CCE

CCE is designed to be emitted and consumed by existing open health AI projects, not to replace them.

## If you maintain a clinical calculator (e.g., an OathMCP-style server)

1. For each calculator, emit a rule specification matching the CCE rule fields (inputs, outputs, UCUM units, domain, rounding, citation).
2. Return a `Candidate` from your tool alongside its normal answer.
3. Add a small conformance vector suite generated from your own test cases (`vectors/` format).
4. On an LLM or user answer, call a CCE checker and attach the `Record` (verdict + witness + provenance) to the response.

CCE gives your calculator an auditable evidence record; it does not require changing your API or adopting Blood.

## If you run an AI evaluation harness (e.g., Inspect AI)

Use [`integrations/inspect_ai/cce_scorer.py`](../integrations/inspect_ai/cce_scorer.py):

- Put `rule_id` and `inputs` in sample metadata.
- Ask the model for `{"outputs":[{"name":...,"value":...,"unit":...}]}`.
- The scorer returns 1.0 for a verified calculation and 0.0 otherwise, with verdict, reason codes, witness token, and provenance in `Score.metadata`.

This adds calculation-level evidence and replayable failure witnesses to rubric or accuracy scoring.

## If you maintain a clinical calculation benchmark (e.g., MedCalc-Bench-style)

- Keep your dataset and scoring; add a CCE rule core + vector suite for the calculations you score.
- Record failures as `mismatch` witnesses with `cce1_` tokens so reviewers can replay a single failing case instead of reading a full eval log.
- **License hygiene:** prefer generating vectors from public guidelines and your own calculations. Check the license of any dataset before deriving fixtures (some benchmarks are CC-BY-SA, others have no declared license).

## If you work with FHIR

- Map a CCE record to FHIR R4 `Provenance` using [`spec/mappings.md`](mappings.md) or `cce provenance --format fhir`.
- Use UCUM codes for units. If your units are not in the CCE subset, canonicalise them with a full UCUM library before creating the case.
- `Provenance.target` references the case and candidate digests; `entity` carries the rule, verdict, and witness digests.

## If you implement CCE in another language

1. Read [`spec/spec.md`](spec/spec.md) and [`schema/cce-v0.schema.json`](../schema/cce-v0.schema.json).
2. Implement the rule core from the published specs and reproduce each rule digest from its canonical spec.
3. Run every file in [`vectors/`](../vectors/) and compare outputs, verdict statuses, reason codes, and witness replay.
4. Report conformance results in your README. No dependency on Python or Blood is required.

## Positioning

CCE is complementary to:

- **calculators** (they produce answers; CCE binds answers to evidence),
- **benchmarks** (they score datasets; CCE gives per-failure witnesses),
- **FHIR/CQL** (they define clinical logic and data; CCE is an evidence layer over deterministic calculations),
- **eval harnesses** (they run evaluations; CCE adds unit-safe, exact-arithmetic verification),
- **provenance standards** (CCE maps into FHIR Provenance and W3C PROV rather than inventing a vocabulary).

## What not to do

- Do not put PHI in cases, candidates, witnesses, or issues.
- Do not describe rules as clinically reviewed or cleared unless a qualified clinician has reviewed them and your organisation has completed the relevant regulatory process.
- Do not rely on CCE vectors as proof of clinical correctness; they prove implementation conformance.
- Do not extend the unit subset ad hoc; propose changes with exact factors and tests.
