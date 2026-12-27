# Conformance vectors

Each JSON file is a `VectorSuite` for one rule. Together they are the cross-language contract: any implementation that passes every suite is conformant for that schema version.

## Running

```sh
cce vectors            # against the Python reference implementation
cce vectors --json     # machine-readable result
```

A small TypeScript (Node.js) runner is also available:

```sh
node scripts/run_vectors.ts            # from the repo root
node scripts/run_vectors.ts --json     # machine-readable result
```

It reproduces rule digests from `rules/manifest.json`, runs every suite/case, and reports pass/fail with no Python dependency.

The Python runner also checks that each suite's `rule_digest` and `rule_version` match the current rule specification, and that every expected witness replays to the same verdict status.

## Format

```json
{
  "schema_version": "cce/0.1",
  "rule_id": "bmi",
  "rule_version": "1.0.0",
  "rule_digest": "sha256:…",
  "cases": [
    {
      "case_id": "bmi-typical",
      "description": "70 kg, 175 cm",
      "inputs": [
        { "name": "weight_kg", "value": "70", "unit": "kg" },
        { "name": "height_cm", "value": "175", "unit": "cm" }
      ],
      "expect": {
        "status": "computed",
        "reason_codes": ["value_match"],
        "outputs": [{ "name": "bmi", "value": "22.9", "unit": "kg/m2" }]
      }
    }
  ]
}
```

- `status: "computed"` — no `candidate`; valid inputs must produce the listed outputs.
- `status: "invalid"` — no `candidate`; inputs must be rejected with the listed reason codes.
- `status: "pass" | "fail" | "invalid" | "error"` — with `candidate.outputs`; the verdict must match the listed status and reason codes.
- `witness_kind` — when present, the verdict must include a witness of that kind whose `replay_token` replays to the same verdict status.
- `reason_codes` are compared as sorted duplicate-free sets.

## Writing a runner in another language

1. Parse the suite and verify `schema_version`, `rule_id`, `rule_version`, and `rule_digest` against your rule spec.
2. For cases without `candidate`, evaluate inputs and compare status, reason codes, and outputs (names, values as strings at the declared precision, units).
3. For cases with `candidate`, run your verification logic and compare verdict status and reason codes.
4. For cases with `witness_kind`, decode the `cce1_...` token (base64url, unpadded canonical JSON), re-evaluate, and confirm the status matches.
5. Report per-case pass/fail.

No Python, Blood, or network access is needed. A vector suite is plain JSON.

## License note

The vectors are original work derived from the cited public formulas and the reference implementation, and are licensed Apache-2.0 with the repository. They are not copied from any benchmark dataset.
