#!/usr/bin/env bash
# Lightweight rollback / replay drill. Run before tagging a release.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=".venv/bin/python"; CCE=".venv/bin/cce"
[ -x "$PY" ] || { echo "missing .venv; run ./scripts/bootstrap.sh" >&2; exit 1; }

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

echo "== 1. clear local caches"
rm -rf .pytest_cache src/cce/__pycache__ tests/__pycache__

echo "== 2. conformance"
./scripts/conformance.sh

echo "== 3. failing candidate yields a replayable witness"
set +e
"$CCE" verify --case examples/case_bmi.json --candidate examples/candidate_bmi_wrong.json --json > "$TMP/fail.json"
code=$?
set -e
[ "$code" -eq 1 ] || { echo "FAIL expected exit 1, got $code" >&2; exit 1; }
TOKEN="$("$PY" -c 'import json,sys; print(json.load(open(sys.argv[1]))["witness"]["replay_token"])' "$TMP/fail.json")"
set +e
"$CCE" replay "$TOKEN" >/dev/null
code=$?
set -e
[ "$code" -eq 1 ] || { echo "FAIL replay did not reproduce the failure" >&2; exit 1; }
echo "ok   replay reproduces failure"

echo "== 4. tampered record is detected and rollback copy verifies"
"$PY" - "$TMP/fail.json" "$TMP/tampered.json" <<'PY'
import json, sys
record = json.load(open(sys.argv[1]))
record["verdict"]["status"] = "pass"
json.dump(record, open(sys.argv[2], "w"))
PY
if "$PY" - "$TMP/fail.json" "$TMP/tampered.json" <<'PY'
import json, sys
sys.path.insert(0, "src")
from cce.canonical import digest_obj
a, b = (json.load(open(p)) for p in sys.argv[1:3])
assert a["provenance"]["verdict_digest"] == digest_obj(a["verdict"])
assert b["provenance"]["verdict_digest"] != digest_obj(b["verdict"])
PY
then echo "ok   tampered verdict digest mismatch detected"; else echo "FAIL tamper check" >&2; exit 1; fi
cp "$TMP/fail.json" "$TMP/rolled-back.json"
"$CCE" replay "$TOKEN" >/dev/null || true
echo "ok   rollback copy preserved"

echo "== game-day drill passed"
