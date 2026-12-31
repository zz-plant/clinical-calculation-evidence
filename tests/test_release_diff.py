"""Tests for release rule-manifest diffing and replay-token upgrade checks."""

from __future__ import annotations

import copy
import json
from pathlib import Path

from cce.cli import EXIT_FAIL, EXIT_PASS, main as cli_main
from cce.engine import build_record
from cce.release_diff import diff_rule_manifests

REPO_ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = REPO_ROOT / "rules" / "manifest.json"


def _load_manifest() -> dict:
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def _sample_peds_token() -> str:
    case = {
        "schema_version": "cce/0.1",
        "case_id": "peds-fail-lb-swap",
        "rule_id": "pediatric_mg_kg_dose",
        "inputs": [
            {"name": "weight_kg", "value": "44", "unit": "[lb_av]"},
            {"name": "dose_per_kg", "value": "15", "unit": "mg/kg"},
            {"name": "max_single_dose", "value": "1000", "unit": "mg"},
        ],
        "seed": 0,
    }
    cand = {
        "schema_version": "cce/0.1",
        "candidate_id": "cand-wrong",
        "rule_id": "pediatric_mg_kg_dose",
        "outputs": [{"name": "dose", "value": "660", "unit": "mg"}],
    }
    rec = build_record(case, cand)
    return rec["witness"]["replay_token"]


def test_diff_identical_manifest_has_no_rotations():
    baseline = _load_manifest()
    report = diff_rule_manifests(baseline, tokens=[_sample_peds_token()])
    s = report["summary"]
    assert s["unchanged"] == s["current_rules"] == 16
    assert s["rotated"] == 0
    assert s["added"] == 0
    assert s["removed"] == 0
    assert s["has_breaking_replay_changes"] is False
    assert s["tokens_checked"] == 1
    assert s["tokens_accepted"] == 1
    assert s["tokens_rejected"] == 0


def test_diff_detects_digest_rotation_addition_and_removal():
    baseline = copy.deepcopy(_load_manifest())
    # Simulate an older pediatric_mg_kg_dose v1.0.0 digest
    for entry in baseline["rules"]:
        if entry["rule_id"] == "pediatric_mg_kg_dose":
            entry["rule_version"] = "1.0.0"
            entry["rule_digest"] = "sha256:" + "0" * 64
    # Remove bmi from baseline so current bmi appears as "added"
    baseline["rules"] = [r for r in baseline["rules"] if r["rule_id"] != "bmi"]
    # Add a retired rule so it appears as "removed"
    baseline["rules"].append(
        {"rule_id": "retired_demo_rule", "rule_version": "1.0.0", "rule_digest": "sha256:" + "f" * 64}
    )

    report = diff_rule_manifests(baseline)
    s = report["summary"]
    assert s["rotated"] == 1
    assert s["added"] == 1
    assert s["removed"] == 1
    assert s["has_breaking_replay_changes"] is True
    assert report["rotated"][0]["rule_id"] == "pediatric_mg_kg_dose"
    assert report["rotated"][0]["replay_compatible"] is False
    assert report["added"][0]["rule_id"] == "bmi"
    assert report["removed"][0]["rule_id"] == "retired_demo_rule"


def test_diff_detects_rejected_legacy_replay_token():
    # Build a synthetic token whose embedded rule_digest differs from current main
    import base64

    from cce.engine import decode_replay_token

    token = _sample_peds_token()
    payload = decode_replay_token(token)
    payload["d"] = "sha256:" + "1" * 64
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    stale_token = "cce1_" + base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")

    report = diff_rule_manifests(_load_manifest(), tokens=[token, stale_token])
    s = report["summary"]
    assert s["tokens_checked"] == 2
    assert s["tokens_accepted"] == 1
    assert s["tokens_rejected"] == 1
    rejected = [t for t in report["tokens"] if not t["accepted"]][0]
    assert rejected["reason_codes"] == ["rule_version_mismatch"]


def test_cli_diff_rules_exit_codes(tmp_path: Path, capsys):
    # Clean manifest passes even with --fail-on-rotation
    rc = cli_main(["diff-rules", "--baseline", str(MANIFEST_PATH), "--fail-on-rotation", "--json"])
    assert rc == EXIT_PASS
    out = json.loads(capsys.readouterr().out)
    assert out["summary"]["rotated"] == 0

    # Rotated baseline fails with --fail-on-rotation
    stale = copy.deepcopy(_load_manifest())
    stale["rules"][0]["rule_digest"] = "sha256:" + "a" * 64
    stale_path = tmp_path / "stale-manifest.json"
    stale_path.write_text(json.dumps(stale), encoding="utf-8")

    rc2 = cli_main(["diff-rules", "--baseline", str(stale_path), "--fail-on-rotation"])
    assert rc2 == EXIT_FAIL
