# Standards mappings

CCE adds one thing: a small evidence record that binds a clinical calculation verdict to its inputs, rule version, seed, toolchain, and witness. Every field that can map to an existing standard does.

## Units: UCUM

- CCE uses **UCUM codes** for all unit strings (`kg`, `cm`, `mg/dL`, `meq/L`, `mm[Hg]`, `mL/min/{1.73_m2}`, `[in_i]`, `[lb_av]`, `1`, ...).
- v0 implements a **minimal UCUM subset** with exact conversion factors (see [`spec.md` §5](spec.md#5-units-minimal-ucum-subset)). It does not claim full UCUM support.
- Unknown codes are rejected, never guessed. Full UCUM implementations (e.g., `Fhir.Metrics`, `ucum-lhc`, `ucum-rs`) can be used upstream to canonicalise units before creating a CCE case.
- No new unit syntax is introduced.

## FHIR R4 Provenance

`cce.provenance.to_fhir_provenance(record)` and `cce provenance --format fhir` emit a `Provenance` resource:

| CCE field | FHIR Provenance element |
| --- | --- |
| `provenance.verdict_digest` | `Provenance.id` (`cce-<first 16 hex>`) and derivation entity `urn:cce:verdict` |
| `provenance.case_digest` | `Provenance.target[0].identifier` (`system: urn:cce:case`) and source entity |
| `provenance.candidate_digest` | `Provenance.target[1].identifier` (`system: urn:cce:candidate`) and source entity |
| `provenance.rule_digest`, `rule_version` | source entity `system: urn:cce:rule` |
| `provenance.witness_digest` | derivation entity `system: urn:cce:witness` (present on failure) |
| `provenance.toolchain_digest`, `checker.name`, `checker.version` | `Provenance.agent[0].who.identifier` (`system: urn:cce:toolchain`) and `display` |
| `verdict.reason_codes` | `Provenance.reason[].coding` (`system: urn:cce:reason`) |
| `recorded_at` / explicit `recorded` | `Provenance.recorded` (instant) |
| schema version | `Provenance.meta.tag` (`system: urn:cce:schema`, `code: cce/0.1`) |

Activity is `VERIFY` from `http://terminology.hl7.org/CodeSystem/v3-DataOperation`.

FHIR `Provenance` is event lineage; for security audit events, map the same fields into `AuditEvent` with the record as the audited entity in your own integration. CCE does not define an `AuditEvent` profile.

Example: [`examples/fhir_provenance.json`](../examples/fhir_provenance.json).

## W3C PROV

`to_w3c_prov(record)` and `cce provenance --format prov` emit PROV-JSON:

| CCE concept | PROV term |
| --- | --- |
| case, candidate, rule, verdict, witness | `entity` (`cce:case`, `cce:candidate`, `cce:rule`, `cce:verdict`, `cce:witness`) with `prov:value` = digest |
| verification run | `activity` `cce:verify` with `prov:startTime` / `prov:endTime`, `cce:seed`, `cce:toolchain` |
| checker | `agent` `cce:checker`, linked by `wasAssociatedWith` |
| inputs consumed | `used` by `cce:verify` |
| verdict generation | `wasGeneratedBy` |
| derivation | `wasDerivedFrom` |

Example: [`examples/w3c_prov.json`](../examples/w3c_prov.json).

## JSON Schema

- Artifacts validate against [`schema/cce-v0.schema.json`](../schema/cce-v0.schema.json) (JSON Schema Draft 2020-12).
- One schema file defines `Case`, `Candidate`, `Verdict`, `Witness`, `Record`, `Provenance`, and `VectorSuite` under `$defs`, with a root `oneOf`.
- Digests are `^sha256:[0-9a-f]{64}$`; replay tokens are `^cce1_[A-Za-z0-9_-]+$`.

## Canonical JSON

Digests use a restricted RFC 8785 (JCS) profile: sorted keys, no insignificant whitespace, UTF-8, decimal measurements as strings. See [`spec.md` §4](spec.md#4-canonical-json-and-digests).

## Build and data provenance (optional)

CCE does not replace SLSA, in-toto, Nix/Guix, or reproducible-builds.org. `toolchain_digest` is an implementation identity, not a supply-chain attestation. If you need build attestations, bind the CCE record into your existing attestation envelope as an artifact digest.
