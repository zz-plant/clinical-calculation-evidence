# Changelog

All notable changes to this project are documented here. The format follows Keep a Changelog and the project uses semantic versioning for the package, with independent versions for the schema (`cce/0.1`) and rules.

## [0.1.8](https://github.com/zz-plant/clinical-calculation-evidence/compare/v0.1.7...v0.1.8) (2027-01-02)


### Features

* add MCP registry manifest, llms.txt, and authoring guide ([#41](https://github.com/zz-plant/clinical-calculation-evidence/issues/41)) ([e316f48](https://github.com/zz-plant/clinical-calculation-evidence/commit/e316f48c489fec80b1a0484131a43cac4d06b5a9))
* flag conflicting same-timestamp FHIR units and add governance map ([#39](https://github.com/zz-plant/clinical-calculation-evidence/issues/39)) ([839f221](https://github.com/zz-plant/clinical-calculation-evidence/commit/839f22126ec4d60f2ea782a8cff75ea4416206d4))


### Documentation

* add paired MCP config and edge front-door navigation ([#42](https://github.com/zz-plant/clinical-calculation-evidence/issues/42)) ([ccecd7a](https://github.com/zz-plant/clinical-calculation-evidence/commit/ccecd7a01576afea3d1b9a954edf6bfa35fc703d))

## [0.1.7](https://github.com/zz-plant/clinical-calculation-evidence/compare/v0.1.6...v0.1.7) (2026-12-31)


### Documentation

* **inspect:** update release wheel URL to v0.1.6 ([#38](https://github.com/zz-plant/clinical-calculation-evidence/issues/38)) ([7871633](https://github.com/zz-plant/clinical-calculation-evidence/commit/78716334fba52e192f914cd3fe6f017cba7ac5f4))
* point release links at v0.1.6 ([3d4ab18](https://github.com/zz-plant/clinical-calculation-evidence/commit/3d4ab18862a2a137aede2655d95a5b2546747b2e))

## [0.1.6](https://github.com/zz-plant/clinical-calculation-evidence/compare/v0.1.5...v0.1.6) (2026-12-31)


### Documentation

* add plain-language terms and refresh release links ([1842970](https://github.com/zz-plant/clinical-calculation-evidence/commit/1842970f5cc9144defbbf3bed6d06c504bb09ae7))

## [0.1.5](https://github.com/zz-plant/clinical-calculation-evidence/compare/v0.1.4...v0.1.5) (2026-12-31)


### Features

* add stdio MCP server, FHIR R4 Bundle extractor, and landscape comparison ([#23](https://github.com/zz-plant/clinical-calculation-evidence/issues/23)) ([7785070](https://github.com/zz-plant/clinical-calculation-evidence/commit/7785070620a939b0e76ec2689e47788f201a51a0))
* add TypeScript conformance runner for vector suites ([#9](https://github.com/zz-plant/clinical-calculation-evidence/issues/9)) ([3022337](https://github.com/zz-plant/clinical-calculation-evidence/commit/30223372ac4664207b12cd097ce43581bb35a9d2)), refs [#5](https://github.com/zz-plant/clinical-calculation-evidence/issues/5)
* **cli:** add rule manifest diff command, zero-PHI security architecture doc, and SARIF CI example ([#35](https://github.com/zz-plant/clinical-calculation-evidence/issues/35)) ([5c7336e](https://github.com/zz-plant/clinical-calculation-evidence/commit/5c7336e4004cfbfb950de66116592045265a92ca))
* **edge:** add network-isolated CCE replay container Worker ([67f0d81](https://github.com/zz-plant/clinical-calculation-evidence/commit/67f0d81f63677c9ae19a8505a34e93d59c929436))
* **edge:** serve the demo at cce.kanav.net ([#31](https://github.com/zz-plant/clinical-calculation-evidence/issues/31)) ([428694e](https://github.com/zz-plant/clinical-calculation-evidence/commit/428694e4e8ef921775648ff39f61a878fb5e6f74))
* **integrations:** add Streamable HTTP MCP, SARIF 2.1.0, OTel attributes, and OpenAI/Anthropic tool adapters ([#26](https://github.com/zz-plant/clinical-calculation-evidence/issues/26)) ([9219235](https://github.com/zz-plant/clinical-calculation-evidence/commit/9219235077b14b417f6231b14b720c1604f6456f))
* **integrations:** compare clincalc results on twelve CCE vectors ([#28](https://github.com/zz-plant/clinical-calculation-evidence/issues/28)) ([4004425](https://github.com/zz-plant/clinical-calculation-evidence/commit/4004425e31274ca6d69753f3c8b76c70cb073db4))
* **mcp:** upgrade MCP server to dual-era 2026-07-28 and add Python 3.13 CI ([#25](https://github.com/zz-plant/clinical-calculation-evidence/issues/25)) ([f052c02](https://github.com/zz-plant/clinical-calculation-evidence/commit/f052c02764c6b4dee58998d9157bc1c737261c11))
* **review:** track clinical review by rule version and digest ([#30](https://github.com/zz-plant/clinical-calculation-evidence/issues/30)) ([69aaa0e](https://github.com/zz-plant/clinical-calculation-evidence/commit/69aaa0e1ba1380755eb8db21ea52d8c9398e847b))


### Bug Fixes

* **inspect:** score the calculation, not the unit spelling or extra decimals ([#19](https://github.com/zz-plant/clinical-calculation-evidence/issues/19)) ([b9b03c5](https://github.com/zz-plant/clinical-calculation-evidence/commit/b9b03c53da2656aaaafa0cef95d3d3a4ca70307f))
* **mcp:** return standard discovery and version negotiation fields ([#32](https://github.com/zz-plant/clinical-calculation-evidence/issues/32)) ([36f37a6](https://github.com/zz-plant/clinical-calculation-evidence/commit/36f37a6469a6ad76969912dab241d45ad1be008a))
* **rules:** cite a source people can open for the pediatric dose rule ([#20](https://github.com/zz-plant/clinical-calculation-evidence/issues/20)) ([e6dfd31](https://github.com/zz-plant/clinical-calculation-evidence/commit/e6dfd31be05826300fd51e88882c2db9061d1151))
* **rules:** cite the right source for corrected calcium and state the vancomycin range ([#18](https://github.com/zz-plant/clinical-calculation-evidence/issues/18)) ([ac9f220](https://github.com/zz-plant/clinical-calculation-evidence/commit/ac9f220b655c3d4213baab42cbdc51fdf99f3b54))
* **tests:** add repo root to pytest path for scripts imports ([d452635](https://github.com/zz-plant/clinical-calculation-evidence/commit/d4526350bcb0c261103ca9c8c353a01eaf021ba7))


### Documentation

* add scoped clinician-engineer outreach draft ([bc36810](https://github.com/zz-plant/clinical-calculation-evidence/commit/bc368107d00cb0d6331a74c0b32a3c00d220e8dc))
* anchor stack framing in concrete clinical-builder tools ([913690d](https://github.com/zz-plant/clinical-calculation-evidence/commit/913690d19d181618d742126a3b638b04eec196da))
* clarify lay explanations in README and landing page ([5775004](https://github.com/zz-plant/clinical-calculation-evidence/commit/5775004cf527f0dbb08e1ef59080ab98ada8fa15))
* cut moat padding, fix stack layers, and tighten copy ([d78c070](https://github.com/zz-plant/clinical-calculation-evidence/commit/d78c070a4dbbd6145c5748f13d03c17227367b37))
* **example:** compare CCE verdicts with HC-08 order outcomes ([#27](https://github.com/zz-plant/clinical-calculation-evidence/issues/27)) ([70b4cf2](https://github.com/zz-plant/clinical-calculation-evidence/commit/70b4cf253cb2e0e3ae54e90c11a8272ad495ab6a))
* **inspect:** run the pediatric example from the signed wheel ([#15](https://github.com/zz-plant/clinical-calculation-evidence/issues/15)) ([80deedf](https://github.com/zz-plant/clinical-calculation-evidence/commit/80deedfc1c60a603ef76fd65f49841e065695235))
* link isolated replay demo from landing page ([a2ab738](https://github.com/zz-plant/clinical-calculation-evidence/commit/a2ab7386e657075faff994a42ffa6547224436cb))
* open the README with the wrong dose ([#22](https://github.com/zz-plant/clinical-calculation-evidence/issues/22)) ([a84ce58](https://github.com/zz-plant/clinical-calculation-evidence/commit/a84ce5842b69b813c01f092bd56adf10c55d273b))
* publish a replayable dose audit and regression plan ([#34](https://github.com/zz-plant/clinical-calculation-evidence/issues/34)) ([f7209b0](https://github.com/zz-plant/clinical-calculation-evidence/commit/f7209b0f4e717f2dcc28b08dfb35310639680985))
* **readme:** lead with the runnable pediatric dose mismatch ([#33](https://github.com/zz-plant/clinical-calculation-evidence/issues/33)) ([3daa460](https://github.com/zz-plant/clinical-calculation-evidence/commit/3daa46066189e3fcdddb65a69b7b156ead2cf903))
* **site:** align hero with social preview and feature pediatric dose example ([4036d67](https://github.com/zz-plant/clinical-calculation-evidence/commit/4036d67d93cec0fb6c0777dd62c177040e0033d3))
* **site:** align the dose headline, social card and audit path ([#29](https://github.com/zz-plant/clinical-calculation-evidence/issues/29)) ([515351b](https://github.com/zz-plant/clinical-calculation-evidence/commit/515351b2dc6306a301018277010a787a8d4c56ec))
* **site:** open the pediatric verdict directly from the landing page ([#13](https://github.com/zz-plant/clinical-calculation-evidence/issues/13)) ([1ae8ed4](https://github.com/zz-plant/clinical-calculation-evidence/commit/1ae8ed4488580977078681ba309de99a069ceec4))
* **site:** reproduce the pediatric dose mismatch with the v0.1.4 wheel ([#12](https://github.com/zz-plant/clinical-calculation-evidence/issues/12)) ([15cc2d5](https://github.com/zz-plant/clinical-calculation-evidence/commit/15cc2d54ce151187e182ea50ddcbe1d0fa43b260))
* turn the outreach draft into a page for reviewers ([#21](https://github.com/zz-plant/clinical-calculation-evidence/issues/21)) ([262d5e2](https://github.com/zz-plant/clinical-calculation-evidence/commit/262d5e27f51f7b8fccc7260d42f01c1daaa19f1b))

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
