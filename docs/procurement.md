# Procurement artifacts

CCE is an offline evidence format. These artifacts make clinical AI state and drift legible without replacing the buyer's existing GRC paperwork.

| Buyer | Paper comfort (not replaced) | Real fear | Repo artifact | Scope boundary |
| --- | --- | --- | --- | --- |
| RevCycle / Prior-Auth | Vendor SLA / disclaimer | Denial spike after a silent policy/prompt bump | `DiffReceipt` (`before_manifest_digest`, `after_manifest_digest`, `metrics_delta`, `threshold_breached`) | Evidence of the delta; does not adjudicate claims or guarantee payment |
| CMIO / Clinical Safety | Committee sign-off | Stale ruleset or orphaned steward | `RunManifest.custody` (`stewards`, `lease_expires_at`, `lease_basis`, state log `ACTIVE → LEASE_EXPIRED → QUARANTINED`) | Declarative state and verifier warnings; runtime routing and quarantine enforcement live elsewhere |
| CISO / Privacy | BAA / SOC 2 / HITRUST | Unlogged downstream hop or egress | `trace-hc-01.json` projection (`traceId`, `blockedByGuard`, `guardVerdict`, `remediationContract`, `networkEgressBytes: 0`, `receipt_digest`) plus sealed records | Guard-intercept evidence for the synthetic harness; not a full network/egress proxy or compliance certificate |
| VP Eng / Platform | Runbooks / Slack history | Unaudited 2 AM bypass | `DiffReceipt.break_glass` (`actor`, `reason`, `capa_ticket`, `expires_at`) | Logged, time-boxed override with a CAPA link; not an incident-response or feature-flag plane |

## What verifiers enforce

- `break_glass_override` requires non-empty `actor`, `reason`, `capa_ticket`, and `expires_at`.
- `trigger` (`threshold_crossed` | `lease_expired` | `manual_audit`) is separate from `action_taken` and from `enforcement_mode` (`observed_only` | `enforced_downstream`), so offline receipts never claim live traffic was blocked.
- Clinical artifacts using `calendar_review` with a static payer table emit a non-blocking warning; `LEASE_EXPIRED` is a warning, not a hard quarantine.
- `cohort_digest` binds the cohort definition (query/strata + denominator rules), not raw identifiers.

## Demo fixture

`examples/green-ci-red-cohort/` shows a green CI report and a failing cohort delta side by side. `contracts/fixtures/v1/` holds the cross-repo compatibility bundle shared with tear-health.
