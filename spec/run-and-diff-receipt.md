# RunManifest and DiffReceipt (v1 draft)

Status: draft, extending the CCE envelope (`cce/0.1`). Schema: [`schema/run-and-diff-receipt.schema.json`](../schema/run-and-diff-receipt.schema.json). Fixtures: [`contracts/fixtures/v1/`](../contracts/fixtures/v1/).

These records make custody declarative and drift visible without turning CCE into a runtime traffic router.

## Envelope and seal

- Both documents reuse CCE canonical JSON (sorted keys, UTF-8, no insignificant whitespace, no binary floats) and full 256-bit SHA-256 digests rendered as lowercase `sha256:<64 hex>`.
- The **signed projection** is the document with the top-level `seal` object removed. `seal.sha256 = digest_obj(canonical_payload(doc))`.
- `seal.ed25519_sig` is optional and covers the `seal.sha256` string. `seal.witness_digest` and `seal.replay_token` are optional and are checked when present.
- `manifest_digest(doc) = digest_obj(doc)` over the full canonical document, including its seal. `DiffReceipt.before_manifest_digest` and `after_manifest_digest` use this value.
- `cohort_digest` is `digest_obj(cohort_definition)`, where `cohort_definition` contains the query/strata specification and denominator rules only — never raw PHI or patient identifiers.

## RunManifest

`risk_class` (`clinical` | `non_clinical`) selects the verification lane.

`custody` is verifier-checked metadata, not runtime enforcement:

- `stewards.clinical`, `stewards.engineering`: named owners.
- `lease_expires_at`, `lease_basis`: `payer_update_cadence` | `drift_slope` | `calendar_review`.
- `quarantine_target`: `manual_queue` | `deterministic_fallback` | `hard_hold`.
- `state`: `ACTIVE` | `LEASE_EXPIRED` | `QUARANTINED`.

`artifacts` binds lowercase digests: `model_digest`, `prompt_hash`, `policy_hash`, `payer_table_hash`, optional `retrieval_index_hash`.

`cohort_summary` binds `cohort_digest`, `sample_size`, and optional `denial_rate`, `calibration_ece`, `abstention_rate`.

## DiffReceipt

- `trigger` (`threshold_crossed` | `lease_expired` | `manual_audit`) is distinct from `custody_transition.action_taken` (`none` | `quarantine_recommended` | `break_glass_override` | `reverted`).
- `enforcement_mode` is `observed_only` or `enforced_downstream`. An offline receipt never claims it blocked live traffic; verifiers preserve the declared mode and never upgrade it.
- `diffs` binds `artifacts_changed`, `cohort_digest`, and `metrics_delta` (`denial_rate_delta`, `calibration_ece_delta`, `abstention_rate_delta`, `threshold_breached`).
- When `action_taken == break_glass_override`, `break_glass` is required with non-empty `actor`, `reason`, `capa_ticket`, and `expires_at`. Overrides are time-boxed and linked to a CAPA ticket; they cannot silently become permanent policy.

## Verifier rules

1. **Seal and schema.** Reject schema violations, uppercase or truncated digests, missing algorithm prefixes, or a seal that does not match the canonical payload.
2. **Threshold binding.** When `trigger == threshold_crossed` and heavy checks run, `diffs.metrics_delta.threshold_breached` is required. With manifests supplied, `before_manifest_digest`, `after_manifest_digest`, `diffs.cohort_digest`, and `diffs.artifacts_changed` must match the manifests.
3. **Break-glass policy.** Reject `break_glass_override` when `break_glass` is absent or when `actor`, `reason`, `capa_ticket`, or `expires_at` is missing or empty. Reject `break_glass` on any other action.
4. **Custody warning.** Warn (non-blocking; `--strict` makes it fail) when `risk_class == clinical`, `lease_basis == calendar_review`, and `artifacts.payer_table_hash` is present (a static crosswalk/table on a calendar lease). A `LEASE_EXPIRED` manifest emits a warning and stays valid: the record is declarative and does not enforce runtime quarantine.
5. **Risk-class fast lane.** For `risk_class == non_clinical`, heavy replay/diff gates are skipped unless `--require-heavy` is set (for external export or schema-contract changes). `heavy_checks_skipped` is reported.

## Cross-repo contract fixtures

`contracts/fixtures/v1/` is the pinned compatibility bundle shared by CCE and tear-health. It contains `compat-pass/`, `diff-threshold-breach/`, `break-glass-valid/`, `break-glass-invalid-missing-capa/`, and `lease-expired-warning/`.

- CCE runs `python scripts/verify_compat.py` (or `cce compat`).
- tear-health runs its own verifier against the same pinned fixture commit (`bun run compat`).
- CI gates run on PRs and on a schedule/dispatch so either repo's schema or digest module change is caught before a release.

These artifacts are engineering evidence; they do not replace legal, privacy, or clinical review.
