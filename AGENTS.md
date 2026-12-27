# Clinical Calculation Evidence (CCE)

Deterministic, replayable, provenance-bearing verdict format for clinical calculations. Python reference implementation + language-independent JSON Schema and conformance vectors.

## Commands

- `./scripts/bootstrap.sh` — create `.venv`, install `.[dev]`, run tests and vectors
- `./scripts/conformance.sh` — tests, vectors, self-check, generator drift, example digests
- `.venv/bin/pytest -q` — full test suite
- `.venv/bin/cce vectors` / `cce self-check` — conformance vectors and seeded property checks
- `./scripts/check-licenses.py` — dependency license-drift check
- `./scripts/game-day.sh` — rollback and replay drill
- `python3 scripts/contract-check.py` — cross-repo contract with `tear-health`
- `python3 scripts/generate_vectors.py` — verify hand-written expectations and regenerate vectors/manifest

## Repo map

- `schema/cce-v0.schema.json` — JSON Schema for cases, candidates, verdicts, witnesses, records, provenance, vector suites
- `spec/` — normative spec, standards mappings, adoption guide
- `rules/` — rule manifest (`manifest.json`) and rule documentation
- `vectors/` — 16 rule suites, 128 conformance cases (language-independent contract)
- `src/cce/` — Python reference engine, exact decimal math, replay tokens, fuzz/shrink, provenance, Inspect AI scorer
- `integrations/inspect_ai/` — Inspect AI scorer, example task, MedCalc-style slice
- `scripts/` — bootstrap, conformance, licenses, game-day, contract, vector generation
- `docs/` — agent boundaries, compatibility/migrations, operations
- `repo-map.json` — machine-readable map

## Invariants

- Rules are code + citations; vectors prove conformance, not clinical correctness. Never describe rules as clinically validated without documented clinician review.
- Exact decimal arithmetic and explicit rounding policy; no binary floats in hashed artifacts.
- Full 256-bit digests; canonical JSON; stable reason codes; schema/rule changes bump versions and regenerate vectors.
- No real patient data or PHI in cases, candidates, vectors, examples, or issues.
- Do not weaken vectors or silently change expectations; hand-written expectations live in `scripts/generate_vectors.py`.
- Copy: concrete, numeric, no AI-writing tics; keep disclaimers.
