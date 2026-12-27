#!/usr/bin/env bash
# Full conformance check: tests, vectors, self-check, generator drift, example digests.
set -euo pipefail
cd "$(dirname "$0")/.."

if [ -x .venv/bin/python ]; then
  PY=".venv/bin/python"
  CCE=".venv/bin/cce"
else
  PY="${PYTHON:-python3}"
  CCE="${CCE_BIN:-cce}"
fi

"$PY" -m pytest -q
"$PY" scripts/verify_compat.py
"$CCE" vectors
"$CCE" self-check
"$PY" - <<'PY'
import json
import sys
from pathlib import Path

sys.path.insert(0, "src")
from cce.identity import TOOLCHAIN_DIGEST

for name in ("record_bmi_ok.json", "record_bmi_wrong.json"):
    record = json.loads(Path("examples", name).read_text())
    if record["provenance"]["toolchain_digest"] != TOOLCHAIN_DIGEST:
        raise SystemExit(f"{name}: stale toolchain_digest; regenerate examples")
print("ok   example records match current toolchain digest")
PY

"$PY" scripts/generate_vectors.py >/dev/null
if ! git diff --exit-code -- vectors rules/manifest.json >/dev/null 2>&1; then
  echo "FAIL vectors or manifest drifted; run scripts/generate_vectors.py and commit" >&2
  exit 1
fi
echo "ok   vectors and manifest are up to date"

if ! cmp -s rules/manifest.json docs/assets/rules.json; then
  echo "FAIL docs/assets/rules.json is stale; copy rules/manifest.json to docs/assets/rules.json" >&2
  exit 1
fi
echo "ok   replay page rule manifest is up to date"

"$PY" scripts/generate_compat_fixtures.py >/dev/null
if ! git diff --exit-code -- contracts/fixtures/v1 examples/green-ci-red-cohort >/dev/null 2>&1; then
  echo "FAIL compat fixtures drifted; run scripts/generate_compat_fixtures.py and commit" >&2
  exit 1
fi
echo "ok   compat fixtures are up to date"
