# Security and Zero-PHI Architecture

This document summarizes CCE's execution model, data boundaries, and cryptographic integrity guarantees for engineering and security reviews. For vulnerability reporting, see [SECURITY.md](../SECURITY.md).

## Execution and Data Boundary

| Property | Behavior | Verification |
| --- | --- | --- |
| **PHI / patient identifiers** | Prohibited. CCE evaluates synthetic calculation inputs and rejects/excludes patient identifiers from shared cross-repo trace contracts. | `src/cce/compat.py` checks for forbidden identifier keys (`mrn`, `birthDate`, `patient`, `patient_name`, `ssn`, `address`, `phone`). |
| **Network egress** | `0` bytes during verification, replay, fuzzing, SARIF export, and OTel attribute extraction. The core package has zero runtime third-party dependencies (`dependencies = []`). | `pyproject.toml`, offline execution of `cce vectors` and `cce self-check`. |
| **Third-party LLM uploads** | None. Rule evaluation uses deterministic exact `Decimal` arithmetic (`src/cce/mathx.py`, `src/cce/engine.py`). | No HTTP client calls exist in the verification core. |
| **Runtime units** | Strict UCUM subset (`src/cce/units.py`); unknown or incompatible units fail deterministically rather than guessing. | `vectors/*.json` unit-conversion and `unit_mismatch` cases. |

## Integrity and Upgrade Semantics

- **Canonical 256-bit digests:** Every evidence record binds `case_digest`, `candidate_digest`, `rule_digest`, `verdict_digest`, and `toolchain_digest` using canonical JSON (sorted keys, no binary floats in hashed payloads).
- **Replay tokens (`cce1_`):** Tokens encode the rule ID, canonical `rule_digest`, canonical inputs, seed, and expected/candidate outputs. Tokens are **integrity-bound, not signed** — attach an outer signature (or Ed25519 receipt in paired `tear-health` runs) when authenticity across trust boundaries is required.
- **Rule digest rotation on upgrade:** Because `rule_digest` covers the rule version, formula, bounds, rounding policy, and citation metadata, updating a rule's citation or formula rotates `rule_digest` and causes previously recorded `cce1_` replay tokens for that rule to return `rule_version_mismatch` on the newer release. Run `cce diff-rules --baseline <old-manifest.json> --tokens <saved-tokens.txt>` before upgrading to separate numeric changes from digest rotations.

## Standards and DevSecOps Interfaces

- **CI quality gates:** `cce sarif --record <record.json> --out results.sarif` emits SARIF 2.1.0 for GitHub Code Scanning (see [examples/ci/cce-sarif-gate.yml](../examples/ci/cce-sarif-gate.yml)).
- **Observability:** `cce.integrations.to_otel_attributes(record)` emits flat, zero-PHI OpenTelemetry GenAI span attributes (`gen_ai.operation.name`, `cce.rule.id`, `cce.rule.digest`, `cce.verdict.status`, `cce.verdict.reason_codes`).
- **Provenance:** `cce provenance --format fhir|prov` maps records to FHIR R4 Provenance and W3C PROV-JSON (`spec/mappings.md`).
- **Agent / tool interfaces:** Zero-dependency stdio and Streamable HTTP MCP server (`cce mcp`) plus OpenAI and Anthropic tool schemas (`src/cce/integrations.py`).

## Scope Boundaries

- Automated conformance vectors, property tests, and differential checks prove deterministic software behavior against cited specifications. They **do not** establish clinical validation, medical advice, legal advice, or regulatory certification.
- External clinical review status is tracked separately per `rule_version` and `rule_digest` in `rules/reviews.json` (see [docs/clinician-review.md](clinician-review.md)).
