# Operations, drift, and incident readiness

CCE is a local library/CLI and specification, not a hosted service. There is no production traffic, canary fleet, or hosted telemetry. The applicable controls are below.

## Trace and identity context

- Every verdict/record carries `case_digest`, `candidate_digest`, `rule_digest`, `toolchain_digest`, `verdict_digest`, and optional `witness_digest`.
- Replay tokens (`cce1_...`) encode the rule digest, inputs, seed, and witness context; `cce replay` reproduces the verdict offline.
- Propagate these digests into your own eval logs or pipeline metadata as correlation IDs.

## Drift detection

- `scripts/conformance.sh` — pytest, vectors, self-check, generator drift, example toolchain digests.
- `scripts/generate_vectors.py` + CI `git diff --exit-code` — vectors and manifest drift.
- `scripts/check-licenses.py` — dependency license drift.
- `scripts/game-day.sh` — clears caches, runs conformance, verifies a failing witness replays, detects tampered records, preserves rollback copies.

## Eval and behavior regression

- `vectors/` pins outputs, verdict statuses, reason codes, and witness replay across 16 rules and 128 cases.
- `integrations/inspect_ai/medcalc_slice.py` is a deterministic 32-case slice across all rules for Inspect AI regression checks.
- Rule changes require updated hand-written expectations and vectors; clinician review status stays explicit.

## Incident readiness

- No hosted runtime to roll back; rollback means reverting the commit/tag and re-running `scripts/game-day.sh` and `scripts/conformance.sh`.
- Keep old checker versions available to re-verify old records by `toolchain_digest`.
- Report security issues per `SECURITY.md`; never include PHI or credentials in issues.
