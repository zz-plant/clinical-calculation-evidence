# Governance and Procurement Mapping for CCE Records and DiffReceipts

> Synthetic evaluation only. CCE is a draft (`cce/0.1`), not medical advice, a medical device, or a clinically validated calculator.

Health system CISOs, CMIOs, and quality committees evaluate calculation tools on auditability, change control, and failure containment. This guide maps CCE records, `RunManifest` files, and `DiffReceipt` objects to those governance needs.

## 1. Field-to-Governance Map

| CCE artifact / field | What it proves | Governance use |
| --- | --- | --- |
| `record.rule_id`, `rule_version`, `rule_digest` | Exact formula implementation and rounding policy executed | Change-control evidence: confirms no silent formula drift between releases |
| `record.inputs[]` (decimal string + UCUM unit) | Exact values and units supplied (`44 [lb_av]` vs `44 kg`) | Root-cause analysis when an upstream EHR or model drops a unit |
| `record.verdict.status`, `reason_codes` | Deterministic `pass` / `fail` / `invalid` with stable codes (`value_mismatch`, `missing_input`, `unit_mismatch`, `out_of_domain`) | Fail-closed gating before an order reaches an EHR |
| `witness.replay_token` (`cce1_...`) | Offline replay handle with inputs and digests | Lets an independent reviewer reproduce a calculation mismatch with zero network access |
| `DiffReceipt` (`examples/green-ci-red-cohort/`) | Prompt hash, policy hash, cohort digest, and cohort denial-rate delta | Catches post-deployment drift where unit CI stays green while a payer or clinical cohort degrades |
| Break-glass fields (`actor`, `reason`, `capa_ticket`, `expires_at`) | Explicit override attribution with expiration | Separates authorized clinical overrides from silent policy bypasses |

## 2. Pairing CCE with `tear-health`

A clinical AI order can fail at two distinct boundaries:

1. **Workflow state boundary (`tear-health`):** Consent revoked, pharmacy hold active, required lab unresolved, coverage ended, or prior-auth criteria updated mid-flight.
2. **Calculation boundary (`CCE`):** Weight in pounds treated as kilograms, missing serum creatinine coerced to normal, or rounding outside rule tolerance.

Run `tear-health` receipts alongside CCE records so an incident review packet answers both questions: *was the chart state still valid when the order fired?* and *was the numeric dose derived from the right formula and UCUM units?*

## 3. Limits

- Conformance vectors verify code against declared rules; they do not establish clinical safety or regulatory clearance.
- Never place real patient identifiers or PHI in CCE cases, records, or issue reports.
