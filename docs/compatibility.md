# Compatibility and migrations

## Versioned surfaces

| Surface | Version | Breaking-change rule |
| --- | --- | --- |
| Schema | `cce/0.1` | Removing or changing a field, reason code, digest meaning, or replay token payload requires a new schema version. |
| Rules | independent `rule_version` + `rule_digest` | Any semantic change bumps `rule_version` and regenerates vectors. |
| Vectors | suite `schema_version` + `rule_digest` | Stale digests fail conformance; regenerate with `scripts/generate_vectors.py`. |
| Replay tokens | `cce1_` prefix + `cce/0.1` payload | Token decode validates version; new payload fields require a version bump. |
| Python package | `clinical-calculation-evidence 0.1.x` | Follow semver; schema/rule changes are documented in `CHANGELOG.md`. |

## Expand and contract

1. **Expand:** add the new schema version or optional field while readers accept both old and new artifacts.
2. **Migrate:** add a migration script or command; regenerate examples, vectors, and manifest; update `spec/spec.md` and `CHANGELOG.md`.
3. **Contract:** remove the old reader/writer once vectors, examples, and downstream integrations move. Delete the old path in the same change.

## Rollback playbook

- Revert the release commit/tag; keep old schema readers during the rollback window.
- Regenerate examples/vectors from the reverted rule core (`scripts/generate_vectors.py`) and rerun `scripts/conformance.sh`.
- Content-addressed digests let old records be re-verified with the matching checker/toolchain version; do not rewrite records in place.
- Record the rollback and migration steps in `CHANGELOG.md`.

## Release notes

`release-please` generates `CHANGELOG.md` from Conventional Commits. Mark breaking changes with `feat!:` / `BREAKING CHANGE:` and include the migration steps above.
