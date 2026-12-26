# Clinical Calculation Evidence (CCE)

**A deterministic, replayable, provenance-bearing verdict format for clinical calculations.**

[![schema](https://img.shields.io/badge/schema-cce%2F0.1-blue)](#versioning)
[![license](https://img.shields.io/badge/license-Apache--2.0-green)](LICENSE)
[![status](https://img.shields.io/badge/status-v0%20draft-orange)](#status-and-safety)

> **Status and safety:** CCE is a v0 draft (`cce/0.1`) and is **not medical advice, not a medical device, and not clinically validated**. The reference rules are a technical demonstration of the evidence format. Every rule must be reviewed by a qualified clinician before any clinical use. Do not use CCE with real patient data until you have completed your own privacy, security, and regulatory review.

CCE is the evidence layer that clinical calculators, AI evaluation harnesses, and FHIR pipelines can all emit and verify. It does not replace them.

- **Language-independent format.** JSON Schema, canonical JSON, full 256-bit SHA-256 digests, stable reason codes, and conformance vectors runnable without Python or Blood.
- **Unit-safe and exact.** UCUM-coded units, exact decimal arithmetic, explicit rounding policy, and domain bounds.
- **Replayable failures.** A failed verdict carries a minimal, seed-replayable witness as a self-contained `cce1_...` token.
- **Standards-aligned.** UCUM units, FHIR R4 `Provenance` and W3C PROV mappings, JSON Schema Draft 2020-12.
- **Complement, not competitor.** Emit CCE records from calculators (e.g., OathMCP-style tools), score LLM outputs with Inspect AI, or map records into FHIR provenance.

## Quickstart

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"

cce vectors                       # run 101 conformance vectors across 12 rules
cce self-check                    # vectors + seeded property tests
pytest                            # full test suite

cce verify --case examples/case_bmi.json --candidate examples/candidate_bmi_wrong.json
cce replay <token-from-output>    # re-execute a witness offline
cce fuzz bmi --seed 0 --trials 500
```

The `verify` command exits `0` for `pass`, `1` for `fail`, `2` for `invalid`, and `3` for `error`.

## What is in this repository

| Path | Contents |
| --- | --- |
| [`schema/cce-v0.schema.json`](schema/cce-v0.schema.json) | JSON Schema for cases, candidates, verdicts, witnesses, records, and vector suites |
| [`spec/spec.md`](spec/spec.md) | Normative specification: artifacts, digests, units, evaluation, witnesses, replay tokens |
| [`spec/mappings.md`](spec/mappings.md) | UCUM subset, FHIR Provenance, W3C PROV, and JSON Schema mappings |
| [`spec/adopting.md`](spec/adopting.md) | How calculators, eval harnesses, benchmarks, and FHIR tools can adopt CCE |
| [`rules/README.md`](rules/README.md) | The 12 reference rules, citations, domains, rounding policies |
| [`vectors/`](vectors/) | 101 language-independent conformance vectors in 12 suites |
| [`src/cce/`](src/cce/) | Python reference implementation (exact decimal math, engine, replay, fuzz/shrink, provenance) |
| [`integrations/inspect_ai/`](integrations/inspect_ai/) | Inspect AI scorer and example task |
| [`examples/`](examples/) | End-to-end case, candidate, record, witness, FHIR, and PROV examples |
| [`scripts/generate_vectors.py`](scripts/generate_vectors.py) | Verifies hand-written expectations and regenerates vector files and the rule manifest |
| [`GOVERNANCE.md`](GOVERNANCE.md) | Open specification change process and clinical-review policy |

## The evidence record

A record binds a case, a candidate answer, a verdict, and (on failure) a witness to content digests:

```json
{
  "schema_version": "cce/0.1",
  "case": { "rule_id": "bmi", "inputs": [{ "name": "weight_kg", "value": "70", "unit": "kg" }] },
  "candidate": { "outputs": [{ "name": "bmi", "value": "25.0", "unit": "kg/m2" }] },
  "verdict": {
    "status": "fail",
    "reason_codes": ["value_mismatch"],
    "rule_version": "1.0.0",
    "rule_digest": "sha256:…",
    "case_digest": "sha256:…",
    "candidate_digest": "sha256:…",
    "expected": [{ "name": "bmi", "value": "22.9", "unit": "kg/m2" }],
    "checker": { "name": "cce-reference", "version": "0.1.0", "toolchain_digest": "sha256:…" }
  },
  "witness": {
    "kind": "mismatch",
    "replay_token": "cce1_…",
    "shrink": { "steps": 0 }
  },
  "provenance": {
    "rule_digest": "sha256:…",
    "toolchain_digest": "sha256:…",
    "seed": 0,
    "verdict_digest": "sha256:…",
    "witness_digest": "sha256:…"
  }
}
```

The `provenance` block answers: **which case, which candidate, which rule version, which checker, which seed, and which witness produced this verdict?** See [`examples/record_bmi_wrong.json`](examples/record_bmi_wrong.json) for a complete record.

## Reference rules

Twelve cited rules cover anthropometrics, renal function, electrolytes, respiratory and cardiac calculations, risk scores, and one weight-based loading dose. Each declares exact inputs with UCUM units and inclusive domains, an explicit rounding policy, its citation, and its digest.

| Rule | Output | Citation |
| --- | --- | --- |
| `bmi` | kg/m2, 1 dp, half-even | WHO |
| `bsa_mosteller` | m2, 2 dp, half-even | Mosteller 1987 |
| `cockcroft_gault` | mL/min, 1 dp, half-even | Cockcroft & Gault 1976 |
| `egfr_ckd_epi_2021` | mL/min/{1.73_m2}, 1 dp, half-even | Inker et al. 2021 |
| `ideal_body_weight_devine` | kg, 1 dp, half-even | Devine 1974 |
| `anion_gap` | meq/L, 1 dp, half-even | Emmett & Narins 1977 |
| `pao2_fio2_ratio` | mm[Hg], 0 dp, half-even | Berlin Definition 2012 |
| `qtc_bazett` | ms, 1 dp, half-even | Bazett 1920 |
| `mean_arterial_pressure` | mm[Hg], 1 dp, half-even | StatPearls |
| `cha2ds2_vasc` | score, integer | Lip et al. 2010 |
| `wells_dvt` | score, integer | Wells et al. 2003 |
| `vancomycin_loading_dose` | mg, 0 dp, half-even | Rybak et al. 2020 |

The full specification, domain bounds, and rounding rationale are in [`rules/README.md`](rules/README.md). Rounding is a declared **house policy** where the cited source does not specify one; that distinction is part of each rule's metadata.

## Design principles

1. **Evidence, not answers.** A verdict says whether a candidate matches a versioned rule at a declared precision and unit, and why not.
2. **Exact by construction.** Measurements are decimal strings, never binary floats. Transcendental terms are evaluated at 50 significant digits and rounded once at the rule's declared precision.
3. **Units are checked, not guessed.** A minimal, documented UCUM subset validates dimensions and converts only with exact factors; unknown codes are rejected.
4. **Failures are replayable.** A failing witness contains a self-contained `cce1_` token encoding the rule digest, inputs, seed, and candidate; `cce replay` reproduces the verdict offline.
5. **Provenance is bound to verdicts.** Every record carries digests of case, candidate, rule, toolchain, verdict, and witness.
6. **Language-independent.** The schema and vectors are the contract; the Python implementation is a reference, not a dependency.

## Inspect AI integration

```python
from cce_scorer import cce_scorer

Task(dataset=samples, solver=[generate()], scorer=cce_scorer())
```

The scorer grades model JSON output against the CCE rule core and attaches the verdict, witness, and provenance to `Score.metadata`. See [`integrations/inspect_ai/README.md`](integrations/inspect_ai/README.md).

## Provenance mappings

- **FHIR R4 `Provenance`** — `cce provenance --record examples/record_bmi_wrong.json --format fhir`
- **W3C PROV-JSON** — `cce provenance --record examples/record_bmi_wrong.json --format prov`

Field-by-field mappings are in [`spec/mappings.md`](spec/mappings.md). No new unit syntax or provenance vocabulary is invented.

## Non-goals

CCE does **not** rebuild clinical calculators, FHIR servers, de-identification, or evaluation frameworks. It does **not** implement full UCUM, provide clinical decision support, or claim regulatory clearance (HIPAA, GDPR, FDA, MDR, IEC 62304). It is a small evidence format and a reference producer.

## Contributing

Issues and pull requests are welcome. Read [`CONTRIBUTING.md`](CONTRIBUTING.md) first. Rule changes require a citation, a declared rounding policy, updated vectors, and clinician review before they are described as clinically reviewed. Do not include real patient data in issues, tests, or vectors.

## License

Apache-2.0. See [`LICENSE`](LICENSE).
