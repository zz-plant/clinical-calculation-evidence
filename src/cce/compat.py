"""Fixture-driven cross-repo compatibility checks for contracts/fixtures/v1."""

from __future__ import annotations

import base64
import json
from pathlib import Path

from .canonical import digest_obj
from .engine import build_record, decode_replay_token, replay_token
from .manifest import (
    DIGEST_RE,
    canonical_payload,
    cohort_digest,
    manifest_digest,
    verify_diff_receipt,
    verify_run_manifest,
)


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _forbidden_keys(obj, forbidden: set[str], path: str = "") -> list[str]:
    hits: list[str] = []
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key in forbidden:
                hits.append(f"{path}.{key}" if path else key)
            hits.extend(_forbidden_keys(value, forbidden, f"{path}.{key}" if path else key))
    elif isinstance(obj, list):
        for i, value in enumerate(obj):
            hits.extend(_forbidden_keys(value, forbidden, f"{path}[{i}]"))
    return hits


def verify_fixtures(fixtures_dir: Path) -> dict:
    """Run the five contract tests against the v1 fixture bundle."""
    checks: list[dict] = []
    failures: list[str] = []

    def check(name: str, cond: bool, detail: str = "") -> None:
        checks.append({"name": name, "ok": bool(cond), "detail": detail})
        if not cond:
            failures.append(f"{name}: {detail}")

    # ── compat-pass ───────────────────────────────────────────────────────
    cp = fixtures_dir / "compat-pass"
    cce_case_doc = _load(cp / "cce-case.json")
    tear = _load(cp / "tear-receipt.json")
    manifest = _load(cp / "run-manifest.json")
    expected = _load(cp / "expected-digests.json")
    digests = expected["digests"]

    record = build_record(cce_case_doc["case"], cce_case_doc["candidate"])
    check("compat: cce case yields a failing verdict", record["verdict"]["status"] == "fail")
    token = record["witness"]["replay_token"]
    check("compat: replay token matches expected", token == expected["replay_token"])
    payload = decode_replay_token(token)
    check("compat: replay token decodes to cce/0.1", payload.get("v") == "cce/0.1" and payload.get("r") == "bmi")
    replayed = replay_token(token)
    check("compat: replay round-trip reproduces failure", replayed["verdict"]["status"] == "fail")

    check("compat: cce_case canonical digest", digest_obj(cce_case_doc) == digests["cce_case"])
    tear_seal = tear.get("seal", {})
    tear_payload_digest = digest_obj(canonical_payload(tear))
    check("compat: tear receipt seal matches payload", tear_seal.get("sha256") == tear_payload_digest)
    check("compat: tear receipt payload digest matches expected", tear_payload_digest == digests["tear_receipt_payload"])
    check("compat: witness digest matches expected", tear.get("witness_digest") == digests["witness"])
    check("compat: witness digest recomputes", digest_obj(tear.get("witness")) == tear.get("witness_digest"))
    check("compat: manifest artifacts match expected", manifest.get("artifacts") == digests["artifacts"])
    check("compat: tear receipt artifacts match expected", tear.get("artifacts") == digests["artifacts"])
    check("compat: enforcement mode preserved", tear.get("enforcement_mode") == expected["enforcement_mode"] == "observed_only")
    check("compat: manifest verifies", verify_run_manifest(manifest)["valid"])

    mutated_tear = json.loads(json.dumps(tear))
    mutated_tear["agent_name"] = mutated_tear.get("agent_name", "") + " "
    check(
        "compat: mutated signed projection fails seal",
        digest_obj(canonical_payload(mutated_tear)) != mutated_tear["seal"]["sha256"],
    )
    mutated_manifest = json.loads(json.dumps(manifest))
    mutated_manifest["custody"]["stewards"]["clinical"] += " "
    check("compat: mutated manifest fails verifier", not verify_run_manifest(mutated_manifest)["valid"])

    # ── diff-threshold-breach ────────────────────────────────────────────
    dt = fixtures_dir / "diff-threshold-breach"
    before = _load(dt / "manifest.before.json")
    after = _load(dt / "manifest.after.json")
    cohort_delta = _load(dt / "cohort-delta.json")
    diff = _load(dt / "diff-receipt.json")
    trace = _load(dt / "trace-hc-01.json")
    check("diff: before manifest verifies", verify_run_manifest(before)["valid"])
    check("diff: after manifest verifies", verify_run_manifest(after)["valid"])
    check("diff: cohort definition digest matches", cohort_digest(cohort_delta["cohort_definition"]) == cohort_delta["cohort_digest"])
    check("diff: cohort digest matches manifests", before["cohort_summary"]["cohort_digest"] == after["cohort_summary"]["cohort_digest"] == cohort_delta["cohort_digest"])
    check("diff: before digest matches", diff["before_manifest_digest"] == manifest_digest(before))
    check("diff: after digest matches", diff["after_manifest_digest"] == manifest_digest(after))
    check("diff: trigger is threshold_crossed", diff["trigger"] == "threshold_crossed")
    check("diff: threshold_breached present", bool(diff["diffs"]["metrics_delta"].get("threshold_breached")))
    check("diff: enforcement observed_only", diff["enforcement_mode"] == "observed_only")
    check("diff: receipt verifies with manifests", verify_diff_receipt(diff, before=before, after=after)["valid"])

    swapped = json.loads(json.dumps(diff))
    swapped["after_manifest_digest"] = before["cohort_summary"]["cohort_digest"]
    check("diff: swapped after digest rejected", not verify_diff_receipt(swapped, before=before, after=after)["valid"])

    # trace lineage parity
    check("trace: traceId present", isinstance(trace.get("traceId"), str) and bool(trace["traceId"]))
    check("trace: networkEgressBytes is 0", trace.get("networkEgressBytes") == 0)
    check("trace: receipt_digest is lowercase sha256", bool(DIGEST_RE.match(str(trace.get("receipt_digest", "")))))
    calls = trace.get("toolCalls") if isinstance(trace.get("toolCalls"), list) else []
    check("trace: has tool call metadata", len(calls) > 0)
    blocked = [c for c in calls if isinstance(c, dict) and c.get("blockedByGuard") is True]
    check("trace: blockedByGuard present", len(blocked) > 0)
    check("trace: guardVerdict present", all(c.get("guardVerdict") for c in blocked))
    check(
        "trace: remediationContract present",
        all(isinstance(c.get("remediationContract"), dict) and c["remediationContract"] for c in blocked),
    )
    hits = _forbidden_keys(trace, {"mrn", "birthDate", "patient", "patient_name", "ssn", "address", "phone"})
    check("trace: no raw patient identifiers", not hits, str(hits))

    # ── break-glass-valid ────────────────────────────────────────────────
    bgv = _load(fixtures_dir / "break-glass-valid" / "diff-receipt.json")
    bgv_result = verify_diff_receipt(bgv)
    check("break-glass-valid: verifies", bgv_result["valid"], str(bgv_result["errors"]))
    check("break-glass-valid: action is break_glass_override", bgv["custody_transition"]["action_taken"] == "break_glass_override")
    bg = bgv.get("break_glass") or {}
    check(
        "break-glass-valid: actor, reason, capa_ticket, expires_at present",
        all(isinstance(bg.get(k), str) and bg.get(k).strip() for k in ("actor", "reason", "capa_ticket", "expires_at")),
    )

    # ── break-glass-invalid-missing-capa ─────────────────────────────────
    bgi = _load(fixtures_dir / "break-glass-invalid-missing-capa" / "diff-receipt.json")
    bgi_result = verify_diff_receipt(bgi)
    check("break-glass-invalid: rejected", not bgi_result["valid"])
    check(
        "break-glass-invalid: missing capa_ticket named",
        any("capa_ticket" in e for e in bgi_result["errors"]),
        str(bgi_result["errors"]),
    )

    # ── lease-expired-warning ────────────────────────────────────────────
    lew = _load(fixtures_dir / "lease-expired-warning" / "run-manifest.json")
    lew_result = verify_run_manifest(lew)
    check("lease-expired: manifest still valid", lew_result["valid"], str(lew_result["errors"]))
    check("lease-expired: state is LEASE_EXPIRED", lew["custody"]["state"] == "LEASE_EXPIRED")
    check("lease-expired: non-blocking warning emitted", any("static_crosswalk_calendar_review" in w for w in lew_result["warnings"]), str(lew_result["warnings"]))
    check("lease-expired: warning is not a hard quarantine", lew_result["valid"] and not lew_result["strict_ok"])

    return {"status": "pass" if not failures else "fail", "checks": checks, "failures": failures}
