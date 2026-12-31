# CCE implementation reference

## What is in this repository

| Path | Contents |
| --- | --- |
| [`schema/cce-v0.schema.json`](../schema/cce-v0.schema.json) | JSON Schema for cases, candidates, verdicts, witnesses, records, and vector suites |
| [`spec/spec.md`](../spec/spec.md) | Normative specification: artifacts, digests, units, evaluation, witnesses, replay tokens |
| [`spec/mappings.md`](../spec/mappings.md) | UCUM subset, FHIR Provenance, W3C PROV, and JSON Schema mappings |
| [`spec/adopting.md`](../spec/adopting.md) | How calculators, eval harnesses, benchmarks, and FHIR tools can adopt CCE |
| [`rules/README.md`](../rules/README.md) | The 16 reference rules, citations, domains, rounding policies |
| [`vectors/`](../vectors/) | 128 language-independent conformance vectors in 16 suites |
| [`src/cce/`](../src/cce/) | Python reference implementation (exact decimal math, engine, replay, fuzz/shrink, provenance) |
| [`integrations/inspect_ai/`](../integrations/inspect_ai/) | Inspect AI scorer and example task |
| [`docs/for-evaluators.md`](../docs/for-evaluators.md) | Evaluator crosswalk for CHAI, AMIE, HealthAdminBench, MedCalc-Bench, OathMCP |
| [`examples/`](../examples/) | End-to-end case, candidate, record, witness, FHIR, and PROV examples |
| [`scripts/generate_vectors.py`](../scripts/generate_vectors.py) | Verifies hand-written expectations and regenerates vector files and the rule manifest |
| [`GOVERNANCE.md`](../GOVERNANCE.md) | Open specification change process and clinical-review policy |
| [`AGENTS.md`](../AGENTS.md) · [`repo-map.json`](../repo-map.json) | Machine-readable repo map, commands, and invariants for contributors and coding agents |
| [`docs/agent-boundaries.md`](../docs/agent-boundaries.md) · [`docs/compatibility.md`](../docs/compatibility.md) | Agent/scorer boundaries and versioning/migrations |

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

The full specification, domain bounds, and rounding rationale are in [`rules/README.md`](../rules/README.md). Rounding is a declared **house policy** where the cited source does not specify one; that distinction is part of each rule's metadata.

## Design principles

1. **Verdicts carry evidence.** A verdict says whether a candidate matches a versioned rule at a declared precision and unit, and why not.
2. **Exact decimal arithmetic.** Measurements are decimal strings, never binary floats. Transcendental terms are evaluated at 50 significant digits and rounded once at the rule's declared precision.
3. **Checked UCUM units.** A minimal, documented UCUM subset validates dimensions and converts only with exact factors; unknown codes are rejected.
4. **Replayable failures.** A failing witness contains a self-contained `cce1_` token encoding the rule digest, inputs, seed, and candidate; `cce replay` reproduces the verdict offline.
5. **Bound provenance.** Every record carries digests of case, candidate, rule, toolchain, verdict, and witness.
6. **Language-independent contract.** The schema and vectors are the contract; the Python implementation is a reference implementation.

## How it compares

Other projects cover adjacent parts of clinical math and agentic calculation:

| Tool or benchmark | Focus | Overlap with CCE | What they cover that CCE does not |
| --- | --- | --- | --- |
| **OathMCP** (`OATH-md/OathMCP`) | Open-source agent-native MCP server for evidence-backed clinical calculators | `cce mcp` exposes deterministic clinical calculators over stdio MCP with explicit units and citations | Broader calculator catalog and clinical app integrations |
| **MedCalc-Bench** / **MedCalc-Bench-Verified** (NCBI/NLM) | Benchmark dataset of medical calculation questions extracted from clinical notes | `integrations/inspect_ai/medcalc_slice.py` grades calculation outputs across 16 rules | Natural-language note extraction benchmark and human-audited Q&A dataset |
| **MedMCP-Calc** | Multi-step MCP benchmark evaluating agents on fuzzy queries, EHR lookups, and chained calculators | `cce mcp` + `cce extract-fhir` provide deterministic MCP tools and FHIR R4 extraction | Multi-step planning, fuzzy query disambiguation, and end-to-end agent orchestration scoring |
| **EHRWorld** / **Hospilot** | Longitudinal multi-agent EHR environments for sequential clinical interventions | Companion [tear-health](https://github.com/zz-plant/tear-health) + CCE test stateful workflow and calculation boundaries | Full simulated hospital environments and long-horizon multi-agent workflows |
| **MDCalc** / EHR-embedded calculators | Clinician-facing reference calculators with editorial boards and EHR integration | Shared cited formulas (e.g. Cockcroft-Gault, CKD-EPI 2021, CHA2DS2-VASc, Wells DVT) | Clinician editorial review, clinical decision support UX, and live EHR deployment |

[Compare clincalc 0.6.1 with CCE](../integrations/clincalc/) on twelve synthetic cases. Inspect the six matches, five numerical or precision differences and one rejected input.

CCE focuses on the verification and evidence layer: exact decimal arithmetic (50-digit transcendental precision, single final round), strict UCUM unit checking, a language-independent JSON Schema with 128 conformance vectors, offline `cce1_` replay tokens, and FHIR R4 `Provenance` / W3C PROV records.
