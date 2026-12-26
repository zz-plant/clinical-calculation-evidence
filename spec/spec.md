# Clinical Calculation Evidence (CCE) specification

- **Schema version:** `cce/0.1`
- **Status:** draft, normative for v0 implementations
- **Schema:** [`schema/cce-v0.schema.json`](../schema/cce-v0.schema.json)

## 1. Scope

CCE defines a small, language-independent evidence format for clinical calculation verdicts. It answers four questions:

1. What was asked? (`Case`)
2. What did the candidate answer? (`Candidate`)
3. Did it match a versioned rule at the declared precision and unit? (`Verdict`)
4. If not, what is the minimal, replayable failing input? (`Witness`)

A `Record` bundles all four with `Provenance` digests.

CCE v0 is deliberately narrow: deterministic calculations with declared inputs, outputs, units, domains, and rounding. It is not a general clinical logic language, a terminology server, or a regulatory submission format.

## 2. Versioning

`cce/0.1` is a draft version. Fields may be added compatibly; removing or changing the meaning of a field requires a new schema version. Rule versions are independent semantic versions (`MAJOR.MINOR.PATCH`) and are pinned by a rule digest.

## 3. Artifacts

All artifacts are UTF-8 JSON and validate against [`schema/cce-v0.schema.json`](../schema/cce-v0.schema.json).

### 3.1 Case

| Field | Required | Meaning |
| --- | --- | --- |
| `schema_version` | yes | `"cce/0.1"` |
| `case_id` | yes | Stable identifier for the case |
| `rule_id` | yes | Rule to evaluate |
| `rule_version` | no | Optional version pin; mismatch yields `invalid` / `rule_version_mismatch` |
| `rule_digest` | no | Optional digest pin; mismatch yields `invalid` / `rule_version_mismatch` |
| `inputs` | yes | Array of `{name, value, unit?}` |
| `seed` | no | Integer seed, default `0`; carried into witnesses and replay tokens |
| `metadata` | no | Free-form object; included in the case digest |

Numeric input values should be decimal strings to preserve exactness. A JSON number is accepted only if it parses exactly as a decimal; binary floats in cases are discouraged. Boolean and enum inputs carry no `unit`.

### 3.2 Candidate

| Field | Required | Meaning |
| --- | --- | --- |
| `schema_version` | yes | `"cce/0.1"` |
| `candidate_id` | yes | Stable identifier for the candidate |
| `rule_id` | yes | Rule the candidate answers |
| `rule_version`, `rule_digest` | no | Optional pins |
| `outputs` | yes | Array of `{name, value, unit?}` |
| `source` | no | Producing system or model identifier |
| `metadata` | no | Free-form object; included in the candidate digest |

Candidate `value` may be a string, integer, or float; it is parsed to a decimal for comparison. A missing `unit` is a candidate failure (`missing_unit`), not a schema error, so malformed candidates can be graded.

### 3.3 Verdict

| Field | Meaning |
| --- | --- |
| `status` | `pass`, `fail`, `invalid`, or `error` |
| `reason_codes` | Non-empty sorted set of codes from the table in §8 |
| `rule_id`, `rule_version`, `rule_digest` | Rule identity and specification digest |
| `case_digest`, `candidate_digest` | Digests of the case and candidate as submitted |
| `seed` | Seed from the case |
| `expected` | Reference outputs (present when inputs are valid) |
| `candidate` | Candidate outputs echoed for audit |
| `steps` | Optional rule computation trace |
| `explanation` | Human-readable summary |
| `checker` | `{name, version, toolchain_digest}` |

Status meanings:

- **`pass`** — inputs valid, candidate matches the expected outputs at declared precision and unit.
- **`fail`** — inputs valid, candidate is wrong, missing, unparseable, or unit-incompatible. A `mismatch` witness is emitted.
- **`invalid`** — the case cannot be evaluated (bad input, missing unit, unknown unit, out of domain, unknown input, version mismatch). An `invalid_input` witness is emitted.
- **`error`** — the checker cannot evaluate the rule (`unknown_rule`, `internal_error`). No witness.

### 3.4 Witness

| Field | Required | Meaning |
| --- | --- | --- |
| `schema_version` | yes | `"cce/0.1"` |
| `kind` | yes | `mismatch`, `invalid_input`, or `invariant_violation` |
| `rule_id`, `rule_digest` | yes | Rule identity pinned at failure time |
| `inputs` | yes | Canonical inputs (sorted by name) reproducing the failure |
| `expected` | mismatch | Reference outputs |
| `candidate` | mismatch | Candidate outputs as submitted |
| `reason_codes` | no | Reason codes for this failure |
| `invariant` | invariant | Invariant identifier |
| `seed` | yes | Seed used |
| `trial` | no | Property-test trial index |
| `replay_token` | yes | Self-contained `cce1_...` token |
| `shrink` | yes | `{steps, evaluations?, original_inputs_digest?}` |

A **mismatch** witness pins the exact failing case. An **invalid_input** witness pins inputs that violate the rule's domain. An **invariant_violation** witness is produced by seeded property testing and carries the *shrunk* minimal input found by the shrinker (§9).

### 3.5 Record and Provenance

A `Record` contains `case`, `candidate`, `verdict`, optional `witness`, `provenance`, and optional `recorded_at`.

`provenance` contains:

- `case_digest`, `candidate_digest`, `rule_id`, `rule_version`, `rule_digest`
- `toolchain_digest` (digest of the checker implementation identity)
- `seed`
- `verdict_digest` (digest of the verdict object)
- `witness_digest` (digest of the witness, or `null`)
- `standards` (mapping notes)

`recorded_at` is metadata outside the hashed verdict. Implementations must not include wall-clock time in a verdict digest.

## 4. Canonical JSON and digests

Digests use SHA-256, rendered as `sha256:<64 lowercase hex>` (full 256 bits, never truncated).

Hashed artifacts are canonicalized as:

- UTF-8, object keys sorted lexicographically, no insignificant whitespace (`,` and `:` separators);
- `ensure_ascii=false`;
- measurements carried as decimal strings and integers as integers, so float formatting never enters a digest.

This is a restricted profile of RFC 8785 (JCS) for the value types CCE hashes. The rule digest is the digest of the canonical JSON of the rule's declarative specification (rule id, version, formula, citation, parameters, rounding policy, inputs, outputs) — not of implementation source code. Implementations in other languages reproduce the digest from the published spec and validate behaviour with the vectors.

## 5. Units (minimal UCUM subset)

CCE v0 recognises the following UCUM codes. It does **not** implement full UCUM. Unknown codes are rejected (`unknown_unit`); dimensionally incompatible conversions are rejected (`unit_mismatch`).

| Dimension | Codes (exact factor to base) |
| --- | --- |
| mass (base kg) | `kg` 1, `g` 0.001, `mg` 0.000001, `[lb_av]` 0.45359237, `[oz_av]` 0.028349523125 |
| length (base m) | `m` 1, `cm` 0.01, `mm` 0.001, `[in_i]` 0.0254, `[ft_i]` 0.3048 |
| time (base s) | `s` 1, `ms` 0.001, `min` 60, `h` 3600 |
| age (base a) | `a` 1 (calendar years are kept distinct from elapsed time) |
| volume (base L) | `L` 1, `dL` 0.1, `mL` 0.001 |
| mass concentration (base kg/L) | `mg/dL` 0.00001, `g/dL` 0.01, `mg/L` 0.000001 |
| charge concentration (base meq/L) | `meq/L` 1 |
| amount concentration (base mmol/L) | `mmol/L` 1 (not interconvertible with `meq/L`) |
| pressure (base mm[Hg]) | `mm[Hg]` 1 |
| GFR (custom) | `mL/min/{1.73_m2}` 1 |
| volume flow (base mL/min) | `mL/min` 1, `L/min` 1000 |
| BMI (custom) | `kg/m2` 1 |
| area (base m2) | `m2` 1 |
| frequency (base /min) | `/min` 1 |
| mass per mass (base mg/kg) | `mg/kg` 1, `g/kg` 1000 |
| dimensionless | `1` 1 |

Conversion is exact decimal arithmetic: `value * factor(from) / factor(to)`.

## 6. Evaluation

1. Validate the case shape and rule identity.
2. For each declared input:
   - reject unknown names (`unknown_input`) and duplicates (`invalid_value`);
   - require every declared input (`missing_input`);
   - decimals: parse an exact finite decimal (`invalid_value`), require a unit (`missing_unit`), require a known UCUM code (`unknown_unit`), convert to the rule's canonical unit (`unit_mismatch`), and enforce inclusive domain bounds (`out_of_domain`);
   - booleans and enums: reject wrong types or choices (`invalid_value`) and unexpected units (`unit_mismatch`).
3. Apply rule cross-field validation (e.g., MAP requires SBP > DBP), reported as `out_of_domain`.
4. Compute raw outputs with exact decimal arithmetic. Transcendental functions are evaluated at 50 significant digits. Round **once** at the final step using the output's declared mode and decimal places, then format with fixed decimal places (normalising negative zero).
5. Compare each declared output with the candidate:
   - missing output → `missing_output`;
   - missing unit → `missing_unit`;
   - unknown unit → `unknown_unit`;
   - incompatible dimension → `unit_mismatch`;
   - unparseable value → `invalid_value`;
   - convert the candidate value to the expected canonical unit and compare numerically with the rounded expected value; equality → match;
   - if unequal, and the candidate value equals the raw unrounded result rounded to the candidate's decimal scale, → `precision_mismatch`; otherwise → `value_mismatch`.

Rounding modes: `half_even` (default in all v0 rules), `half_away_from_zero`, `half_toward_zero`, `toward_zero`, `away_from_zero`, `ceiling`, `floor`.

## 7. Replay tokens

A replay token is self-contained and offline-decodable:

```
cce1_ + base64url( canonical_json(payload) )   # no padding
```

Payload fields:

| Key | Meaning |
| --- | --- |
| `v` | `"cce/0.1"` |
| `r` | rule id |
| `d` | rule digest at witness creation |
| `i` | canonical inputs (sorted by name) |
| `s` | seed |
| `k` | witness kind |
| `e` | expected outputs (mismatch) |
| `c` | candidate outputs (mismatch) |
| `rc` | reason codes |
| `p` | invariant id (invariant violations) |

Replay recomputes the verdict from the rule core. If the current rule digest differs from `d`, replay returns `error` / `rule_version_mismatch`. Replay is deterministic: the same token against the same rule version yields the same verdict.

## 8. Reason codes

| Code | Status | Meaning |
| --- | --- | --- |
| `value_match` | pass | Candidate matched |
| `value_mismatch` | fail | Candidate differs from expected |
| `precision_mismatch` | fail | Candidate reported the unrounded value instead of declared precision |
| `unit_mismatch` | fail / invalid | Unit has the wrong dimension |
| `missing_unit` | fail / invalid | Unit omitted |
| `unknown_unit` | fail / invalid | UCUM code not in the supported subset |
| `missing_output` | fail | Candidate omitted a declared output |
| `missing_input` | invalid | Case omitted a declared input |
| `unknown_input` | invalid | Case supplied an undeclared input |
| `out_of_domain` | invalid | Input outside the rule's domain or cross-field check |
| `invalid_value` | fail / invalid / error | Unparseable value or malformed token |
| `unknown_rule` | error | Rule id not found |
| `rule_version_mismatch` | invalid / error | Pinned version/digest does not match |
| `invariant_violation` | fail | Property invariant failed |
| `schema_invalid` | invalid / error | Artifact shape invalid |
| `internal_error` | error | Checker failure |

Reason codes are a sorted, duplicate-free set in a verdict.

## 9. Property testing, invariants, and shrinking

Rules may declare invariants (bounds, monotonicity, factor effects). `cce fuzz RULE --seed S --trials N` draws in-domain inputs from a deterministic SplitMix64 tape seeded by `S`, then checks every invariant.

On violation, the input is shrunk deterministically:

1. decimal inputs bisect toward the domain minimum on the declared quantum grid (keeping the invariant violated);
2. simpler candidates are tried (fewer decimal places, powers of ten);
3. booleans try `false`; enums try declared choices in order.

The resulting minimal input is emitted as an `invariant_violation` witness with a replay token. Shrinking is a deterministic heuristic, not a proof of global minimality.

## 10. Conformance vectors

Each file in `vectors/` is a `VectorSuite`:

```json
{
  "schema_version": "cce/0.1",
  "rule_id": "bmi",
  "rule_version": "1.0.0",
  "rule_digest": "sha256:…",
  "cases": [
    {
      "case_id": "bmi-typical",
      "inputs": [{"name": "weight_kg", "value": "70", "unit": "kg"}],
      "expect": {"status": "computed", "reason_codes": ["value_match"],
                 "outputs": [{"name": "bmi", "value": "22.9", "unit": "kg/m2"}]}
    }
  ]
}
```

- A case without `candidate` expects `status: "computed"` (valid inputs) or `"invalid"` (bad inputs) and, when computed, the exact reference outputs.
- A case with `candidate` expects a verdict status (`pass`, `fail`, `invalid`, `error`), reason codes, and optionally `witness_kind`. A witness expectation must replay to the same verdict status.
- Implementations must fail conformance if `rule_digest` or `rule_version` differs from their own rule specification.
- Vectors are the cross-language contract. A new implementation in any language is conformant when it passes every suite.

## 11. Trust boundaries

- Rules are code and citations are human-reviewable metadata; vectors are evidence of conformance, not proof of clinical correctness.
- Replay tokens are integrity-bound by digests but are **not signed**. Authenticity and non-repudiation belong to the surrounding provenance/signature layer (e.g., FHIR Provenance, Sigstore, in-toto).
- `recorded_at` and signature timestamps are outside hashed verdicts.
- CCE v0 has no concept of PHI; cases and candidates must be de-identified before sharing.
