# Governance

Clinical Calculation Evidence is an open specification and reference implementation. It is intended to be implementable and governable by the broader open health AI community, not owned by a single vendor.

## Principles

- **Open specification.** The schema, spec, and vectors are public and licensed Apache-2.0. Anyone may implement them without permission or a dependency on this repository.
- **Language independence.** Conformance is defined by the vectors, not by the reference implementation. Implementations in any language can be listed in the README.
- **Small surface.** Prefer mapping to existing standards (UCUM, FHIR Provenance, W3C PROV, JSON Schema) over adding new vocabulary.
- **Clinical humility.** Rules are technical artifacts until a qualified clinician reviews them. Review status must be stated explicitly and never implied.
- **No PHI.** Cases, candidates, witnesses, vectors, issues, and examples contain no real patient data.

## Change process

- Schema and spec changes are proposed through public issues and pull requests with a rationale and test updates.
- Additive changes compatible with `cce/0.1` may land in the draft series. Breaking changes require a new schema version (`cce/0.2`, `cce/1.0`) and a migration note.
- Rules carry independent semantic versions and content digests. A semantic rule change bumps `rule_version` and regenerates vectors.
- Vector expectations are hand-written in `scripts/generate_vectors.py`; snapshots are not accepted as expectations.
- Clinical review of a rule must be recorded (reviewer role, date, scope) before any "clinically reviewed" claim.

## Implementations

To add an implementation, open a pull request with:

1. a link to the implementation,
2. the schema/rule versions it supports,
3. a conformance result covering every suite in `vectors/`.

## Licensing and patents

Contributions are accepted under Apache-2.0, which includes an express patent grant. No contributor licence agreement beyond the Developer Certificate of Origin sign-off in commits is required.
