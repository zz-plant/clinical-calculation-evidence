# Security policy

## Scope

CCE is a specification, a reference implementation, and conformance vectors. It is a v0 draft and is not intended for production clinical use.

Security-relevant areas include:

- incorrect rule evaluation that could mislead a calculation verdict;
- unit or rounding errors in the reference implementation;
- digest canonicalisation ambiguities;
- replay-token parsing bugs (unbounded decoding, crashes on malformed tokens);
- JSON Schema or validator bypasses;
- provenance mapping mistakes that misattribute a record.

## Reporting

Please report vulnerabilities privately through GitHub Security Advisories for this repository. Do not open a public issue for an exploitable problem. Include a minimal reproduction and the affected version.

## Trust boundaries

- Replay tokens are integrity-bound by digests but are **not signed**. Do not treat a token or record as authentic without an outer signature or trusted provenance channel.
- `recorded_at` and provenance timestamps are outside hashed verdicts.
- The UCUM support is a minimal subset; unknown units are rejected rather than guessed.
- Rules and vectors demonstrate the format; they are not clinical validation.

## No PHI

Do not include protected health information in issues, pull requests, test fixtures, or example records.

## Supported versions

| Version | Supported |
| --- | --- |
| 0.1.x (schema `cce/0.1`) | security fixes only |

## Supply chain and release integrity

- Dependency updates: Dependabot PRs are grouped, cooled down, and require CI (tests, conformance, license drift).
- License drift: `python scripts/check-licenses.py` fails on GPL/AGPL/SSPL/UNLICENSED or unknown dependency licenses outside the allowlist.
- Releases: tag-triggered workflow builds sdist/wheel, attests SLSA provenance, signs artifacts with Sigstore, and publishes to PyPI via OIDC trusted publishing (no long-lived registry token).
- Vectors and manifest drift: `scripts/conformance.sh` regenerates and fails on `git diff`.
- Agent boundaries: see `docs/agent-boundaries.md` and `docs/operations.md`.
