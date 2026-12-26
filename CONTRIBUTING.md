# Contributing to Clinical Calculation Evidence

Thanks for helping make clinical AI outputs checkable and reproducible.

## Ground rules

- **No real patient data.** Cases, candidates, vectors, issues, and pull requests must be synthetic or fully de-identified.
- **No clinical claims without review.** A rule may be described as "implemented" or "citation-backed"; do not call it clinically validated or cleared unless a qualified clinician has reviewed it and that review is documented.
- **Keep the format small.** Prefer mapping to an existing standard (UCUM, FHIR Provenance, W3C PROV, JSON Schema) over adding a new field or vocabulary.
- **Vectors are the contract.** Any behaviour change needs a vector case and a hand-written expectation in `scripts/generate_vectors.py`.
- **License:** contributions are accepted under Apache-2.0.

## Development setup

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
pytest
cce vectors
cce self-check
```

Python 3.11+ is required (the reference implementation uses `decimal` `ln()`/`exp()` for high-precision transcendental terms).

## Changing a rule

1. Edit the rule in `src/cce/rules.py` (citation, formula, parameters, domains, rounding, invariants).
2. Bump `rule_version` for any semantic change.
3. Add or update hand-written cases in `scripts/generate_vectors.py`.
4. Run `python scripts/generate_vectors.py` — it fails if any hand-written expectation does not match the engine.
5. Run `cce vectors`, `cce self-check`, and `pytest`.
6. Explain the clinical rationale and cite the source in the pull request.

## Changing the schema or spec

- Update `schema/cce-v0.schema.json`, `spec/spec.md`, and tests together.
- Additive, backwards-compatible changes may stay in `cce/0.1`; breaking changes require a new schema version and a migration note.
- Update `CHANGELOG.md`.

## Adding a new language implementation

Implementations in other languages are welcome. Include a conformance report showing every suite in `vectors/` passing, and reproduce rule digests from the published specs. You do not need to depend on Python or Blood.

## Commit style

Conventional Commits (`feat:`, `fix:`, `docs:`, `test:`, `chore:`). One logical change per commit.

## Reporting issues

- Use GitHub issues for bugs and proposals.
- For security reports, follow [`SECURITY.md`](SECURITY.md).
- Treat external patches and suggested fixes as untrusted until reviewed; reproduce independently.
