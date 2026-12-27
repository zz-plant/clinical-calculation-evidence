# green-ci-red-cohort

Synthetic contrast fixture: unit/schema/golden-prompt checks pass while a payer cohort delta crosses the denial-rate threshold.

The canonical compatibility copies live in [`contracts/fixtures/v1/`](../../contracts/fixtures/v1/). Run the contrast check with:

```sh
python3 scripts/reproduce_green_ci_red_cohort.py
```

It verifies:

- `ci-report.json` is green (`status: "pass"`).
- `manifest.before.json` and `manifest.after.json` verify, and the policy/prompt hashes changed while the model and payer-table hashes stayed fixed.
- `cohort-metrics.json` binds its definition via `cohort_digest` and shows `denial_rate_delta: 0.05`, crossing the `denial_rate_delta > +0.04` threshold.
- `diff-receipt.json` verifies against both manifests with `trigger: "threshold_crossed"`, `enforcement_mode: "observed_only"`, and `action_taken: "quarantine_recommended"`.
- `trace-hc-01.json` is a minimal guarded HC-01 lineage projection with `networkEgressBytes: 0`, blocked guard metadata, a remediation contract, and a valid receipt digest.
