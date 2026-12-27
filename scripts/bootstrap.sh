#!/usr/bin/env bash
# Single-command bootstrap for CCE contributors and coding agents.
set -euo pipefail
cd "$(dirname "$0")/.."

if ! command -v python3 >/dev/null 2>&1; then
  echo "python3 is required (pinned in .tool-versions: python 3.12)" >&2
  exit 1
fi
python3 - <<'PY'
import sys
if sys.version_info < (3, 11):
    raise SystemExit("CCE requires Python 3.11+")
PY
[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip install -q -e ".[dev]"
.venv/bin/pytest -q
.venv/bin/cce vectors
.venv/bin/cce self-check
echo "== bootstrap complete"
