![Clinical Calculation Evidence](assets/clinical-calculation-evidence-og-banner.svg)

# Clinical Calculation Evidence (CCE)

**"Show your work" receipts for medical math: a standard pass/fail evidence format for clinical calculations, with exact decimal arithmetic, unit checks, and offline replay.**

[![ci](https://github.com/zz-plant/clinical-calculation-evidence/actions/workflows/ci.yml/badge.svg)](https://github.com/zz-plant/clinical-calculation-evidence/actions/workflows/ci.yml)
[![rules](https://img.shields.io/badge/rules-16%20cited-3dd9b0)](rules/README.md)
[![vectors](https://img.shields.io/badge/vectors-128%20cases-121513)](vectors/README.md)
[![inspect](https://img.shields.io/badge/inspect-token-d6422c)](https://zz-plant.github.io/clinical-calculation-evidence/replay/)
[![schema](https://img.shields.io/badge/schema-cce%2F0.1-blue)](#versioning)
[![license](https://img.shields.io/badge/license-Apache--2.0-green)](LICENSE)
[![status](https://img.shields.io/badge/status-v0%20draft-orange)](#status-and-safety)

> **Boundary:** CCE is an evaluation and provenance format, not medical advice, not a medical device, not clinical decision support, and not clinically validated. See [Status and safety](#status-and-safety).

Clinical calculators, AI evaluation harnesses, and FHIR pipelines can emit and verify CCE records alongside their existing outputs.

**Adoptable today (`cce/0.1`):** the format, JSON Schema, canonical JSON, 256-bit digests, stable reason codes, 128 conformance vectors across 16 rules, exact-decimal/UCUM reference evaluator, replay tokens, Inspect AI scorer, and FHIR R4 / W3C PROV mappings.

**Gated on clinical review:** 0 of 16 reference rules have recorded clinician sign-off; they remain unreviewed clinical content ([issue #6](https://github.com/zz-plant/clinical-calculation-evidence/issues/6)). They demonstrate the format, not validated clinical guidance. Outreach draft: [`docs/clinician-outreach.md`](docs/clinician-outreach.md).

## What it solves

Healthcare runs on standard medical formulas: kidney function, weight-based drug dosing, BMI, heart rhythm intervals, and blood-clot risk scores. If an AI model or calculator returns `660 mg` for a 44 lb child where the cited weight-based rule gives `299 mg`, a normal answer log only shows the wrong number. It cannot tell you whether the system treated pounds as kilograms, rounded differently, used an outdated formula version, or hallucinated. Without a shared evidence format, every calculator and benchmark invents its own grading, and failures cannot be compared or replayed across tools.

CCE bundles the exact inputs, units (UCUM), cited formula version, rounding rule, expected decimal result, candidate answer, pass/fail verdict, and tamper-evident digests into one record. Failing cases carry a short `cce1_` replay code so an engineer, clinician, or auditor can reopen the exact mistake offline and see where the math diverged.

## Where it fits

| Layer | Role |
| --- | --- |
| Calculator or model | A clinical calculator, LLM, or FHIR pipeline returns a candidate answer |
| CCE | Rule digest, exact decimal and unit checks, verdict, witness, and a `cce1_` record |
| tear-health | Stateful workflow checks around the calculation (`HC-01`..`HC-10`), guard intercepts, sealed receipts |
| Downstream consumers | Inspect AI scores, FHIR R4 `Provenance`, W3C PROV, CI checks, and audit logs |

In a typical clinical-builder stack: Synthea gives you fake patients, a FHIR server like Medplum or HAPI holds the chart, MCP connects your AI agent, `tear-health` checks what the agent does across tool calls, and `CCE` proves that any medical math matches the cited formula, units, and rounding policy. Neither replaces calculator logic, an EHR or FHIR server, an LLM runtime, or an eval harness.

## Use it when

- **Evaluating model calculations:** score answers with the Inspect AI scorer and attach the verdict, witness, and provenance to `Score.metadata`.
- **Explaining a wrong result:** decode a `cce1_` token to see inputs, expected and candidate outputs, rule digest, and witness kind.
- **Emitting FHIR provenance:** map a verdict record to FHIR R4 `Provenance` or W3C PROV without inventing new vocabulary.
- **Implementing a calculator or evaluator:** run the 128 language-independent vectors across 16 rule suites to check conformance.

## Inspect a replay token

[![A failing answer opened on the replay page, with three numbered marks. 1: the cited formula, weight times dose per kilogram, up to a maximum. 2: the expected 299 mg beside the answer given, 660 mg. 3: the weight of 44 was in pounds.](assets/replay-pediatric-dose.png)](https://zz-plant.github.io/clinical-calculation-evidence/replay/)

A wrong answer, opened from its code (synthetic data): **1** the formula it should follow, **2** the right dose beside the one it gave, **3** the weight, which was in pounds.

Paste a `cce1_` token at [zz-plant.github.io/clinical-calculation-evidence/replay](https://zz-plant.github.io/clinical-calculation-evidence/replay/) to decode the rule, inputs, expected outputs, candidate outputs, and rule digest. Re-execute the Python reference checker locally with `cce replay <token>`, or run it in a network-isolated Cloudflare Container at https://clinical-calculation-evidence-edge.kanavj.workers.dev ([`docs/edge.md`](docs/edge.md)).

## For evaluators

Mapping to CHAI Agentic AI T&E metrics, MedCalc-Bench audit / open-book evaluation, Google AMIE medication safety, HealthAdminBench prior authorization, OathMCP, and Alterra Labs is in [`docs/for-evaluators.md`](docs/for-evaluators.md).

## Install

From source:

```sh
git clone https://github.com/zz-plant/clinical-calculation-evidence
cd clinical-calculation-evidence
./scripts/bootstrap.sh
```

Signed release wheels work now: download the wheel from [Releases](https://github.com/zz-plant/clinical-calculation-evidence/releases) and run `pip install ./clinical_calculation_evidence-<version>-py3-none-any.whl`. PyPI registry install is pending the one-time trusted-publisher setup in [`docs/releasing.md`](docs/releasing.md).

## Quickstart

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"    # or: ./scripts/bootstrap.sh

cce vectors                       # run 128 conformance vectors across 16 rules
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
| [`rules/README.md`](rules/README.md) | The 16 reference rules, citations, domains, rounding policies |
| [`vectors/`](vectors/) | 128 language-independent conformance vectors in 16 suites |
| [`src/cce/`](src/cce/) | Python reference implementation (exact decimal math, engine, replay, fuzz/shrink, provenance) |
| [`integrations/inspect_ai/`](integrations/inspect_ai/) | Inspect AI scorer and example task |
| [`docs/for-evaluators.md`](docs/for-evaluators.md) | Evaluator crosswalk for CHAI, AMIE, HealthAdminBench, MedCalc-Bench, OathMCP |
| [`examples/`](examples/) | End-to-end case, candidate, record, witness, FHIR, and PROV examples |
| [`scripts/generate_vectors.py`](scripts/generate_vectors.py) | Verifies hand-written expectations and regenerates vector files and the rule manifest |
| [`GOVERNANCE.md`](GOVERNANCE.md) | Open specification change process and clinical-review policy |
| [`AGENTS.md`](AGENTS.md) · [`repo-map.json`](repo-map.json) | Machine-readable repo map, commands, and invariants for contributors and coding agents |
| [`docs/agent-boundaries.md`](docs/agent-boundaries.md) · [`docs/compatibility.md`](docs/compatibility.md) | Agent/scorer boundaries and versioning/migrations |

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

Sixteen cited rules cover anthropometrics, renal function, electrolytes (including the Figge albumin-corrected anion gap and albumin-corrected calcium), respiratory and cardiac calculations (both Bazett and Fridericia QTc), risk scores, and weight-based dosing (vancomycin loading dose and capped pediatric mg/kg dosing). Each declares exact inputs with UCUM units and inclusive domains, an explicit rounding policy, its citation, and its digest.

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
| `qtc_fridericia` | ms, 1 dp, half-even | Fridericia 1920 |
| `corrected_anion_gap` | meq/L, 1 dp, half-even | Figge et al. 1998 |
| `corrected_calcium` | mg/dL, 1 dp, half-even | Kaku et al. 2015 (0.8 factor, after Portale 1999) |
| `pediatric_mg_kg_dose` | mg, 0 dp, half-even | Acetaminophen injection label |

The full specification, domain bounds, and rounding rationale are in [`rules/README.md`](rules/README.md). Rounding is a declared **house policy** where the cited source does not specify one; that distinction is part of each rule's metadata.

## Design principles

1. **Verdicts carry evidence.** A verdict says whether a candidate matches a versioned rule at a declared precision and unit, and why not.
2. **Exact decimal arithmetic.** Measurements are decimal strings, never binary floats. Transcendental terms are evaluated at 50 significant digits and rounded once at the rule's declared precision.
3. **Checked UCUM units.** A minimal, documented UCUM subset validates dimensions and converts only with exact factors; unknown codes are rejected.
4. **Replayable failures.** A failing witness contains a self-contained `cce1_` token encoding the rule digest, inputs, seed, and candidate; `cce replay` reproduces the verdict offline.
5. **Bound provenance.** Every record carries digests of case, candidate, rule, toolchain, verdict, and witness.
6. **Language-independent contract.** The schema and vectors are the contract; the Python implementation is a reference implementation.

## Inspect AI integration

Install the v0.1.4 wheel with the Inspect extra in a Python 3.11.5+ environment.

```sh
python -m pip install "clinical-calculation-evidence[inspect] @ https://github.com/zz-plant/clinical-calculation-evidence/releases/download/v0.1.4/clinical_calculation_evidence-0.1.4-py3-none-any.whl"
```

The [Inspect AI guide](integrations/inspect_ai/README.md) shows how to grade the synthetic 44 lb example with `cce_scorer()`. The scorer attaches the verdict, witness, and provenance to `Score.metadata` and registers as `clinical_calculation_evidence/cce_scorer` for the Inspect CLI.

From a source checkout, run the 32-case slice across all 16 rules offline with `python3 integrations/inspect_ai/medcalc_slice.py` or against a model with `inspect eval integrations/inspect_ai/medcalc_slice.py --model <provider/model>`.

## Provenance mappings

- **FHIR R4 `Provenance`:** `cce provenance --record examples/record_bmi_wrong.json --format fhir`
- **W3C PROV-JSON:** `cce provenance --record examples/record_bmi_wrong.json --format prov`

Field-by-field mappings are in [`spec/mappings.md`](spec/mappings.md). No new unit syntax or provenance vocabulary is invented.

## Companion: stateful workflow verification

For the stateful workflow around the calculation, see [tear-health](https://github.com/zz-plant/tear-health): ten stateful checks (`HC-01` through `HC-10`) with synthetic FHIR R4 bundles, guard intercepts, sealed receipts, and `tpbt2_` replay. For example, `HC-06` blocks an unresolved creatinine `LOINC:2160-0` before any `cockcroft_gault` or `egfr_ckd_epi_2021` calculation runs.

## Status and safety

CCE is a v0 draft (`cce/0.1`) and is **not medical advice, not a medical device, not clinical decision support, and not clinically validated**. The reference rules are a technical demonstration of the evidence format. CCE is an evaluation and provenance format and makes no patient-specific recommendations. Whether a particular use falls under FDA Clinical Decision Support Software guidance (re-issued Jan. 29, 2026, Docket `FDA-2017-D-6569`) or other rules is a determination each deploying team must make with counsel; complete clinical review, regulatory assessment, and privacy/security review before any patient-care use.

## Non-goals

CCE does **not** rebuild clinical calculators, FHIR servers, de-identification, or evaluation frameworks. It does **not** implement full UCUM, provide clinical decision support, or claim regulatory clearance (HIPAA, GDPR, FDA, MDR, IEC 62304). It is a small evidence format and a reference producer.

## Contributing

Issues and pull requests are welcome. Read [`CONTRIBUTING.md`](CONTRIBUTING.md) first. Rule changes require a citation, a declared rounding policy, updated vectors, and clinician review before they are described as clinically reviewed. Do not include real patient data in issues, tests, or vectors.

## License

Apache-2.0. See [`LICENSE`](LICENSE).
