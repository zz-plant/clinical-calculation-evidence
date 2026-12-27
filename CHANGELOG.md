# Changelog

All notable changes to this project are documented here. The format follows Keep a Changelog and the project uses semantic versioning for the package, with independent versions for the schema (`cce/0.1`) and rules.

## [Unreleased]

### Added

- Expanded the reference core from 12 to 16 cited rules: added `qtc_fridericia`, `corrected_anion_gap`, `corrected_calcium`, and `pediatric_mg_kg_dose`, with clinical informatics scope notes.
- Expanded conformance vectors from 101 to 128 cases across 16 suites.
- Added the Inspect AI `inspect_ai` package entry point, the `inspect_scorer` module, and a 32-case MedCalc-style slice covering all 16 rules.
- Added strict FHIR R4 `Provenance` output and updated examples/records for the expanded rule set.

## [0.1.0] - 2026-12-26

### Added

- `cce/0.1` JSON Schema for cases, candidates, verdicts, witnesses, records, provenance, and vector suites.
- Normative specification covering canonical JSON, 256-bit digests, a minimal exact UCUM subset, evaluation and rounding semantics, reason codes, replay tokens, property testing/shrinking, and conformance.
- Twelve cited reference rules with declared domains, UCUM units, rounding policies, and rule digests: BMI, Mosteller BSA, Cockcroft-Gault, CKD-EPI 2021 eGFR, Devine IBW, anion gap, PaO2/FiO2 ratio, Bazett QTc, MAP, CHA2DS2-VASc, Wells DVT, and vancomycin loading dose.
- 101 conformance vector cases across 12 suites.
- Python reference implementation: exact decimal engine, verdict/witness generation, self-contained `cce1_` replay tokens, seeded SplitMix64 property testing with deterministic shrinking, and CLI.
- Provenance mappings to FHIR R4 `Provenance` and W3C PROV-JSON.
- Inspect AI scorer and example task.
- End-to-end examples: passing and failing records, replayable witness, FHIR and PROV mappings.
