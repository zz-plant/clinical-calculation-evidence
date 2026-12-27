# For evaluators

A one-page map from healthcare AI evaluation and calculation frameworks to CCE artifacts. CCE is a v0 draft (`cce/0.1`) and is **not medical advice, not a medical device, not clinical decision support, and not clinically validated**. The 16 reference rules demonstrate the evidence format; no clinician review is recorded yet.

## What CCE is

- A deterministic, replayable, provenance-bearing verdict format for clinical calculations.
- A JSON Schema (`schema/cce-v0.schema.json`), normative spec (`spec/spec.md`), 16 cited rules (`rules/manifest.json`), 128 conformance vectors (`vectors/`), and a Python reference implementation.
- Exact decimal arithmetic, a minimal exact UCUM subset, cited rounding policy, rule digests, expected vs candidate outputs, reason codes, and `cce1_` replay tokens.
- FHIR R4 Provenance and W3C PROV mappings (`spec/mappings.md`).
- A `RunManifest`/`DiffReceipt` contract (`schema/run-and-diff-receipt.schema.json`, `spec/run-and-diff-receipt.md`) for cohort and policy-change evidence.

## What it is not

- Not a clinical calculator recommendation or a claim that the reference rules are clinically reviewed.
- Not a GUI or computer-use evaluator; it grades calculation outputs and evidence.
- Not an MCP server. CCE ships a Python library, CLI, JSON Schema, and an Inspect AI scorer; `tear-health` owns the stdio MCP bridge for stateful workflow tests.
- Not a replacement for real-chart benchmarks such as ClinicianBench, PhysicianBench, or HealthAdminBench. It is the calculation evidence layer their numeric actions can emit.

## Evaluator mapping

| Framework or lab | Relevant CCE artifact |
|---|---|
| **CHAI Agentic AI T&E Framework** | Policy-Compliant Task Completion and Constraint Violation Rate for numeric actions: CCE records carry the rule digest, inputs, expected outputs, candidate outputs, witness kind, and reason codes. `cce replay <token>` re-executes the rule. |
| **MedCalc-Bench audit / open-book evaluation** | The audit found formula errors and showed open-book prompting raises accuracy. CCE is the open-book contract: `cce list-rules --json`, `cce show-rule cockcroft_gault --json`, `cce vectors`, and `cce replay <token>`. Every rule has a citation, declared rounding policy, input domains, and a content digest. |
| **Google AMIE / longitudinal medication safety** | `cha2ds2_vasc`, `cockcroft_gault`, `egfr_ckd_epi_2021`, `vancomycin_loading_dose`, and `pediatric_mg_kg_dose` cover common anticoagulation and dosing calculations. Residual errors in Alterra’s post-training work (creatinine clearance miscalculation, wrong condition rule, anticoagulant transitions) are the failure modes this format binds. |
| **Alterra Labs ClinicianBench** | `cce1_` tokens decode at https://zz-plant.github.io/clinical-calculation-evidence/replay/ and re-execute locally with `cce replay <token>`. CCE rules are unreviewed; use the format and vectors, not clinical validation claims. |
| **HealthAdminBench / prior authorization** | `RunManifest`/`DiffReceipt` and `examples/green-ci-red-cohort`: CI is green, payer cohort denial-rate delta crosses +0.04, and a diff receipt binds before/after manifests, prompt and policy hashes, cohort definition digest, and action taken. |
| **OathMCP / clinical calculator MCP servers** | OathMCP-style tools can emit CCE records as their evidence format. See `integrations/oathmcp/README.md` for the field mapping. |
| **Inspect AI** | `integrations/inspect_ai/` contains a scorer, example task, and a 32-case MedCalc-style slice; the scorer attaches verdict, witness, and provenance to `Score.metadata`. |

## Commands

```sh
./scripts/bootstrap.sh
.venv/bin/cce vectors
.venv/bin/cce self-check
.venv/bin/cce compat
.venv/bin/cce list-rules --json
.venv/bin/cce show-rule cockcroft_gault --json
.venv/bin/cce replay <cce1_token>
```

## Replay and provenance

A `cce1_` token is base64url JSON carrying the rule id, inputs, expected outputs, candidate outputs, rule digest, reason codes, and witness kind. The token inspector at https://zz-plant.github.io/clinical-calculation-evidence/replay/ decodes and compares the numbers; full re-execution runs the Python reference checker locally.

`cce manifest verify <file>` and `cce diff verify <file>` validate the shared RunManifest/DiffReceipt contract used with tear-health.

## Review status

Rules are code plus citations; vectors prove conformance, not clinical correctness. Clinical review must be recorded (reviewer role, date, scope) before any “clinically reviewed” claim. See `GOVERNANCE.md` and [issue #6](https://github.com/zz-plant/clinical-calculation-evidence/issues/6). For an integration conversation, open an issue with the framework or benchmark and the artifact you need.
