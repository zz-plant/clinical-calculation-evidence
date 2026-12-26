# FHIR integration

CCE maps onto FHIR R4 `Provenance` without inventing a new provenance vocabulary.

- Mapping table: [`spec/mappings.md`](../../spec/mappings.md#fhir-r4-provenance)
- Example output: [`examples/fhir_provenance.json`](../../examples/fhir_provenance.json)
- Generator: `cce.provenance.to_fhir_provenance(record, recorded=...)` or `cce provenance --record FILE --format fhir`

Key bindings:

- `target` → case digest and candidate digest (`urn:cce:case`, `urn:cce:candidate`)
- `entity` → case, candidate, rule, verdict, witness digests
- `agent` → checker name/version and toolchain digest
- `reason` → verdict reason codes
- `activity` → `VERIFY` (`v3-DataOperation`)
- `recorded` → caller-supplied instant (outside the hashed verdict)

`Provenance` models event lineage. For security audit logging, copy the same identifiers into a FHIR `AuditEvent` in your own integration; CCE does not ship an `AuditEvent` profile.
