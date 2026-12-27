# Changelog

All notable changes to this project are documented here. The format follows Keep a Changelog and the project uses semantic versioning for the package, with independent versions for the schema (`cce/0.1`) and rules.

## [0.1.4](https://github.com/zz-plant/clinical-calculation-evidence/compare/v0.1.3...v0.1.4) (2026-12-27)


### Features

* **site:** add use-case paths, diff artifact, icons, and calculation mark ([6e15d76](https://github.com/zz-plant/clinical-calculation-evidence/commit/6e15d7696d50b652188eb0641ea2cca70c5f1d29))
* **site:** plain-language positioning and evidence-plate art direction ([087c27f](https://github.com/zz-plant/clinical-calculation-evidence/commit/087c27f647060ed546db2429d2ec8920ade27b0e))


### Documentation

* **readme:** add ecosystem fit and audience paths, drop redundant feature list ([075143d](https://github.com/zz-plant/clinical-calculation-evidence/commit/075143d44f34e85e6b2f09a80942dd0921bc5fa8))
* remove AI copywriting tics and sharpen the CCE tagline ([144d289](https://github.com/zz-plant/clinical-calculation-evidence/commit/144d28998dd4f0566a3e4ebd5e26bc2e2ac53a16))
* separate adoptable format from unreviewed clinical rules ([c34ce37](https://github.com/zz-plant/clinical-calculation-evidence/commit/c34ce377fcef47ef2f1ed82f6b1116b683385b4e))
* **site:** explain what CCE is, why it matters, and where it fits ([f13f924](https://github.com/zz-plant/clinical-calculation-evidence/commit/f13f9243cdca3425d380065d410ecd10512676bd))

## [0.1.3](https://github.com/zz-plant/clinical-calculation-evidence/compare/v0.1.2...v0.1.3) (2026-12-27)


### Documentation

* align visual system, social preview, and replay page ([514ad6a](https://github.com/zz-plant/clinical-calculation-evidence/commit/514ad6a80c1a0f4b07ddd6ecab9cbc399b9c6e77))
* point landing page at v0.1.2 ([2e0647b](https://github.com/zz-plant/clinical-calculation-evidence/commit/2e0647b0340f6d5b97c58b954c7a93a0c5fca7f3))
* retheme site with self-hosted Literata and Commit Mono ([f06ef2a](https://github.com/zz-plant/clinical-calculation-evidence/commit/f06ef2ac6e3370de5bb466136e270b3c90991b52))

## [0.1.2](https://github.com/zz-plant/clinical-calculation-evidence/compare/v0.1.1...v0.1.2) (2026-12-27)


### Documentation

* add evaluator crosswalk and OathMCP mapping ([a70a28a](https://github.com/zz-plant/clinical-calculation-evidence/commit/a70a28a9e269907501b2bd8b0e5bf29cdd18f565))
* add landing page and badges ([5197fdc](https://github.com/zz-plant/clinical-calculation-evidence/commit/5197fdc70b40d8e70596524ba550722209b090a8))
* add Open Graph metadata and social preview to Pages ([d31d15f](https://github.com/zz-plant/clinical-calculation-evidence/commit/d31d15fd7465b66960b1a2e7f91811dc670dcc4b))
* add replay token inspector and rule manifest sync check ([c21bcec](https://github.com/zz-plant/clinical-calculation-evidence/commit/c21bcecfa0368f97bab0a4faf377dc3fedf5a142))
* add social preview banner and upload note ([65a8a42](https://github.com/zz-plant/clinical-calculation-evidence/commit/65a8a42cf77efc1744dfa4ec7e12e68ced1daf6a))
* add token inspector badge ([5d4c847](https://github.com/zz-plant/clinical-calculation-evidence/commit/5d4c8473ce988051a866212281a5c507d69ce1bc))

## [0.1.1](https://github.com/zz-plant/clinical-calculation-evidence/compare/v0.1.0...v0.1.1) (2026-12-27)


### Features

* add CCE v0 clinical calculation evidence format ([d15edb2](https://github.com/zz-plant/clinical-calculation-evidence/commit/d15edb246c8801b860ca1ebfe12de53a2c66f7f1))
* add run manifests, diff receipts, and shared compat fixtures ([1f5023f](https://github.com/zz-plant/clinical-calculation-evidence/commit/1f5023fb1f3afdf8aca81933dc5af2a963b3f958))
* expand to 16 high-alert rules, 128 vectors, Inspect AI entry point, and strict FHIR Provenance ([9671bfb](https://github.com/zz-plant/clinical-calculation-evidence/commit/9671bfb777679e483b011a0b7dccb1ec16afe0a4))


### Bug Fixes

* check tear-health receipt bundle digests in contract test ([8b964b5](https://github.com/zz-plant/clinical-calculation-evidence/commit/8b964b5e1a903ee43eec27586d7ac8714db72e69))
* package schema and vectors with wheel and sdist ([9c0a0dc](https://github.com/zz-plant/clinical-calculation-evidence/commit/9c0a0dc220eac9bfecdfb9bfd9c02c9aa28677eb))
* refresh example records for current toolchain digest ([69ec7d5](https://github.com/zz-plant/clinical-calculation-evidence/commit/69ec7d5923c4b794eb40b5d0a5df0ce533ef026e))
* require Python 3.11.5+ to drop vulnerable soupsieve 2.10 from lockfile ([f1da236](https://github.com/zz-plant/clinical-calculation-evidence/commit/f1da2363ecfad7bf98d7c4a6a1cb8489930032f3))
* update links, URLs, changelog, and companion docs ([192c61b](https://github.com/zz-plant/clinical-calculation-evidence/commit/192c61bcfa7c126b00ed1465cfcdf9f87e4be9a3))


### Documentation

* clarify regulatory scope, add CI badge and issue templates ([9c61f63](https://github.com/zz-plant/clinical-calculation-evidence/commit/9c61f63667338e4a504096bf47d01b25f178d42e))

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
