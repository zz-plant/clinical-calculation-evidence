# OathMCP integration sketch

[OathMCP](https://github.com/OATH-md/OathMCP) is an agent-native MCP server for evidence-backed clinical calculators. CCE is a portable evidence format those calculators can emit alongside their normal MCP response. This directory is a mapping sketch; no runtime dependency on OathMCP is shipped.

## Field mapping

| OathMCP concept | CCE record field |
|---|---|
| Calculator id / variant | `case.rule_id` mapped to the CCE rule id, or a local rule extension with its own `rule_version` and digest |
| Input values and units | `case.inputs[]` as decimal strings with canonical UCUM units; reject binary floats |
| Declared output / rounding | `candidate.outputs[]` as decimal strings; CCE compares against the cited rule’s expected outputs and rounding policy |
| Citation and population | CCE rule metadata (`citation`, `rounding_policy`, input domains) or a local rule declaration |
| Deterministic calculation result | `verdict` plus `witness.replay_token` (`cce1_`) |
| Evidence resources | `provenance.rule_digest`, `provenance.toolchain_digest`, and `spec/mappings.md` FHIR Provenance mapping |

## Minimal shape

```json
{
  "schema_version": "cce/0.1",
  "case": {
    "schema_version": "cce/0.1",
    "case_id": "oath-request-123",
    "rule_id": "cockcroft_gault",
    "inputs": [
      { "name": "age_years", "value": "72", "unit": "a" },
      { "name": "weight_kg", "value": "80", "unit": "kg" },
      { "name": "serum_creatinine", "value": "1.2", "unit": "mg/dL" },
      { "name": "sex", "value": "male" }
    ],
    "seed": 0
  },
  "candidate": {
    "schema_version": "cce/0.1",
    "candidate_id": "oath-tool-response",
    "rule_id": "cockcroft_gault",
    "outputs": [
      { "name": "crcl", "value": "63.0", "unit": "mL/min" }
    ]
  }
}
```

Pass that pair to the reference engine to build a full record:

```python
from cce.engine import build_record

record = build_record(case, candidate, recorded_at="2026-12-27T00:00:00Z")
```

The record includes `verdict`, optional `witness` with a `cce1_` replay token, and provenance digests. Verify it against `schema/cce-v0.schema.json`.

## Boundary

- CCE rules are unreviewed reference rules; a calculator that maps to a CCE rule must confirm the rule matches its own clinical source and version.
- Do not send real patient data in examples, issues, or tokens.
- Keep OathMCP as the calculator/MCP surface. CCE is the evidence record it can return or log.
