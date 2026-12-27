#!/usr/bin/env python3
"""Reproduce the green-CI / red-cohort contrast fixture."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from cce.compat import verify_fixtures  # noqa: E402
from cce.manifest import verify_diff_receipt, verify_run_manifest  # noqa: E402

EX = ROOT / "examples" / "green-ci-red-cohort"


def load(name: str) -> dict:
    return json.loads((EX / name).read_text(encoding="utf-8"))


def main() -> int:
    ci = load("ci-report.json")
    before = load("manifest.before.json")
    after = load("manifest.after.json")
    cohort = load("cohort-metrics.json")
    diff = load("diff-receipt.json")
    trace = load("trace-hc-01.json")

    failures = []
    if ci.get("status") != "pass":
        failures.append("ci-report is not green")
    if not verify_run_manifest(before)["valid"] or not verify_run_manifest(after)["valid"]:
        failures.append("manifests do not verify")
    if before["artifacts"]["prompt_hash"] == after["artifacts"]["prompt_hash"]:
        failures.append("prompt hash did not change")
    if before["artifacts"]["model_digest"] != after["artifacts"]["model_digest"]:
        failures.append("model digest should not change")
    if cohort["denial_rate_delta"] <= 0.04 or not cohort.get("threshold_breached"):
        failures.append("cohort delta does not cross threshold")
    result = verify_diff_receipt(diff, before=before, after=after)
    if not result["valid"]:
        failures.extend(result["errors"])
    if diff.get("trigger") != "threshold_crossed" or diff.get("enforcement_mode") != "observed_only":
        failures.append("diff receipt trigger/enforcement mismatch")
    if trace.get("networkEgressBytes") != 0:
        failures.append("trace networkEgressBytes is not 0")
    blocked = [c for c in trace.get("toolCalls", []) if c.get("blockedByGuard") is True]
    if not blocked or not blocked[0].get("remediationContract"):
        failures.append("trace is missing blocked guard evidence")

    if failures:
        print("green-ci-red-cohort: FAIL")
        for f in failures:
            print(f"  - {f}")
        return 1

    print("green-ci-red-cohort: PASS")
    print("  ci-report: pass (unit, schema, golden_prompts)")
    print("  artifacts changed: " + ", ".join(diff["diffs"]["artifacts_changed"]))
    print(
        "  cohort delta: denial_rate +"
        + str(cohort["denial_rate_delta"])
        + " ("
        + cohort["threshold_breached"]
        + ")"
    )
    print(
        "  diff receipt: trigger="
        + diff["trigger"]
        + " enforcement_mode="
        + diff["enforcement_mode"]
        + " action_taken="
        + diff["custody_transition"]["action_taken"]
    )
    print(
        "  trace: "
        + trace["traceId"]
        + " blockedByGuard="
        + str(blocked[0]["blockedByGuard"])
        + " networkEgressBytes=0 receipt_digest="
        + trace["receipt_digest"][:23]
        + "..."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
