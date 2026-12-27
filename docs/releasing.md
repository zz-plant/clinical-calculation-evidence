# Releasing

Releases are tag-driven (`v*`). `.github/workflows/release.yml` builds, verifies, attests SLSA provenance, signs artifacts with Sigstore, and creates a GitHub release. Publishing to PyPI is a separate job gated by `PUBLISH_PYPI=true` and uses OIDC trusted publishing (no long-lived PyPI token).

## One-time trusted publisher setup (PyPI)

1. Create or claim the `clinical-calculation-evidence` project on PyPI.
2. In the project's Publishing settings, add a GitHub publisher:
   - Owner: `zz-plant`
   - Repository: `clinical-calculation-evidence`
   - Workflow filename: `release.yml`
   - Environment: `pypi`
3. In GitHub, create the `pypi` environment (optional protection rules) and set the repository variable `PUBLISH_PYPI` to `true` when ready to publish.

## Cut a release

1. Merge the release-please PR (or bump the version in `pyproject.toml` and run `uv lock`).
2. Push the `vX.Y.Z` tag.
3. Confirm the workflow run is green, artifacts are signed, and the PyPI release appears.

## Before tagging

```sh
./scripts/bootstrap.sh
./scripts/conformance.sh
python scripts/check-licenses.py
./scripts/game-day.sh
```

## Rollback

See `docs/compatibility.md`. Revert the tag/commit, regenerate examples/vectors if rules changed, and keep the previous checker version available for old `toolchain_digest` values.

## Bump the pinned tear-health verifier commit

The `compat` workflow checks out `zz-plant/tear-health` at the SHA pinned in `.github/workflows/compat.yml`. After changing tear-health `scripts/verify-compat.ts` or its canonical JSON/digest module:

1. Push the tear-health change and record the new commit SHA.
2. Update `ref:` in `.github/workflows/compat.yml` to that SHA.
3. Run `python3 scripts/verify_compat.py` and `bun run ../tear-health/scripts/verify-compat.ts` locally.
4. Confirm `compat` passes on the PR (or run it via `workflow_dispatch`).

## Social preview

Upload `assets/social-preview.png` (1280×640, rendered from `assets/clinical-calculation-evidence-og-banner.svg`) under GitHub repo Settings → General → Social preview. The landing page at `docs/index.html` is the homepage URL.
