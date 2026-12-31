# For evaluators

**Terms:** CCE record = calculation receipt. Witness = the failing case plus its replayable `cce1_` token (schema field `witness_kind`). UCUM = standard unit codes. Provenance = where the number came from. MCP = Model Context Protocol. SARIF = code-scanning report format.

A one-page map from healthcare AI evaluation and calculation frameworks to CCE artifacts. CCE is a v0 draft (`cce/0.1`) and is **not medical advice, not a medical device, not clinical decision support, and not clinically validated**. The 16 reference rules demonstrate the evidence format; no clinician review is recorded yet.

## Scope

- A deterministic verdict format for clinical calculations, with replayable provenance.
- A JSON Schema (`schema/cce-v0.schema.json`), normative spec (`spec/spec.md`), 16 cited rules (`rules/manifest.json`), 128 conformance vectors (`vectors/`), and a Python reference implementation.
- Exact decimal arithmetic, a minimal exact UCUM subset, cited rounding policy, rule digests, expected vs candidate outputs, reason codes, and `cce1_` replay tokens.
- FHIR R4 Provenance and W3C PROV mappings (`spec/mappings.md`).
- A `RunManifest`/`DiffReceipt` contract (`schema/run-and-diff-receipt.schema.json`, `spec/run-and-diff-receipt.md`) for cohort and policy-change evidence.

## Boundaries

- The 16 reference rules demonstrate the evidence format; no clinician review is recorded yet.
- CCE grades calculation outputs and evidence. It has no GUI or computer-use evaluator.
- CCE ships a Python library, CLI, zero-dependency stdio MCP server (`cce mcp`), FHIR R4 Bundle extractor (`cce extract-fhir`), JSON Schema, and an Inspect AI scorer. Stateful workflow fault tests live in `tear-health`.
- Real-chart benchmarks such as ClinicianBench, PhysicianBench, and HealthAdminBench measure broader agent behavior; CCE is the calculation evidence layer their numeric actions can emit.

## Evaluator mapping

| Framework or lab | Relevant CCE artifact |
|---|---|
| **CHAI Agentic AI T&E Framework** | Policy-Compliant Task Completion and Constraint Violation Rate for numeric actions: CCE records carry the rule digest, inputs, expected outputs, candidate outputs, worked-example kind (`witness_kind`), and reason codes. `cce replay <token>` re-executes the rule. |
| **MedCalc-Bench audit / open-book evaluation** | The audit found formula errors and showed open-book prompting raises accuracy. CCE is the open-book contract: `cce list-rules --json`, `cce show-rule cockcroft_gault --json`, `cce vectors`, and `cce replay <token>`. Every rule has a citation, declared rounding policy, input domains, and a content digest. |
| **Google AMIE / longitudinal medication safety** | `cha2ds2_vasc`, `cockcroft_gault`, `egfr_ckd_epi_2021`, `vancomycin_loading_dose`, and `pediatric_mg_kg_dose` cover common anticoagulation and dosing calculations. Residual errors in Alterra’s post-training work (creatinine clearance miscalculation, wrong condition rule, anticoagulant transitions) are the failure modes this format binds. |
| **Alterra Labs ClinicianBench** | `cce1_` tokens decode at https://zz-plant.github.io/clinical-calculation-evidence/replay/ and re-execute locally with `cce replay <token>`. CCE rules are unreviewed; use the format and vectors, not clinical validation claims. |
| **HealthAdminBench / prior authorization** | `RunManifest`/`DiffReceipt` and `examples/green-ci-red-cohort`: CI is green, payer cohort denial-rate delta crosses +0.04, and a diff receipt binds before/after manifests, prompt and policy hashes, cohort definition digest, and action taken. |
| **OathMCP / MedMCP-Calc / clinical calculator MCP servers** | `cce mcp` exposes all 16 rules, `cce_evaluate`, `cce_verify`, `cce_replay`, `cce_provenance`, and `cce_extract_fhir` over stdio JSON-RPC. OathMCP and MedMCP-Calc cover broader calculator catalogs and multi-step planning; CCE supplies the exact-decimal verdict, `cce1_` worked example, and FHIR `Provenance` layer. |
| **Inspect AI** | `integrations/inspect_ai/` contains a scorer, example task, and a 32-case MedCalc-style slice; the scorer attaches verdict, worked example, and provenance to `Score.metadata`. |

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

A `cce1_` token is base64url JSON carrying the rule id, inputs, expected outputs, candidate outputs, rule digest, reason codes, and worked-example kind (`witness_kind`). The token inspector at https://zz-plant.github.io/clinical-calculation-evidence/replay/ decodes and compares the numbers; full re-execution runs the Python reference checker locally.

`cce manifest verify <file>` and `cce diff verify <file>` validate the shared RunManifest/DiffReceipt contract used with tear-health.

## Review status

Rules are code plus citations; vectors prove conformance, not clinical correctness. Clinical review must be recorded (reviewer role, date, scope) before any “clinically reviewed” claim. See `GOVERNANCE.md` and [issue #6](https://github.com/zz-plant/clinical-calculation-evidence/issues/6). For an integration conversation, open an issue with the framework or benchmark and the artifact you need.
