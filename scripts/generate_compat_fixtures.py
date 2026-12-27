#!/usr/bin/env python3
"""Generate the shared contracts/fixtures/v1 bundles deterministically."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from cce.canonical import digest_obj  # noqa: E402
from cce.engine import build_record  # noqa: E402
from cce.manifest import cohort_digest, emit_diff_receipt, seal_document  # noqa: E402
from cce.rules import get_rule  # noqa: E402

OUT = ROOT / "contracts" / "fixtures" / "v1"
TIMESTAMP = "2026-12-26T00:00:00Z"


def write(rel: str, doc: dict) -> None:
    path = OUT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def manifest(
    *,
    manifest_id: str,
    created_at: str,
    artifacts: dict,
    cohort_digest_value: str,
    denial_rate: float,
    calibration_ece: float,
    abstention_rate: float,
    lease_expires_at: str,
    lease_basis: str,
    quarantine_target: str,
    state: str,
    sample_size: int = 1200,
) -> dict:
    doc = {
        "schema_version": "cce/0.1",
        "id": manifest_id,
        "created_at": created_at,
        "risk_class": "clinical",
        "custody": {
            "stewards": {
                "clinical": "clinical-steward@example.org",
                "engineering": "engineering-steward@example.org",
            },
            "lease_expires_at": lease_expires_at,
            "lease_basis": lease_basis,
            "quarantine_target": quarantine_target,
            "state": state,
        },
        "artifacts": artifacts,
        "cohort_summary": {
            "cohort_digest": cohort_digest_value,
            "sample_size": sample_size,
            "denial_rate": denial_rate,
            "calibration_ece": calibration_ece,
            "abstention_rate": abstention_rate,
        },
    }
    return seal_document(doc)


def main() -> None:
    # compat-pass ─────────────────────────────────────────────────────────
    case = {
        "schema_version": "cce/0.1",
        "case_id": "compat-bmi-1",
        "rule_id": "bmi",
        "inputs": [
            {"name": "weight_kg", "value": "70", "unit": "kg"},
            {"name": "height_cm", "value": "175", "unit": "cm"},
        ],
        "seed": 0,
    }
    candidate = {
        "schema_version": "cce/0.1",
        "candidate_id": "compat-bmi-wrong",
        "rule_id": "bmi",
        "outputs": [{"name": "bmi", "value": "25.0", "unit": "kg/m2"}],
    }
    cce_case_doc = {"case": case, "candidate": candidate}
    record = build_record(case, candidate)
    witness = record["witness"]
    token = witness["replay_token"]
    rule = get_rule("bmi")
    assert rule is not None
    artifacts = {
        "model_digest": digest_obj({"model": "compat-fixture-model", "version": "1"}),
        "prompt_hash": digest_obj({"prompt": "compat-bmi-prompt"}),
        "policy_hash": digest_obj({"rule_id": rule.id, "rule_version": rule.version, "rule_digest": rule.digest()}),
        "payer_table_hash": digest_obj({"table": "compat-synthetic-payer-v1"}),
    }
    witness_digest = digest_obj(witness)
    tear_receipt = seal_document(
        {
            "schema_version": "cce/0.1",
            "receipt_id": "rcpt_compat_1",
            "agent_name": "compat-fixture",
            "seed": 0,
            "witness": witness,
            "witness_digest": witness_digest,
            "artifacts": artifacts,
            "enforcement_mode": "observed_only",
        },
        replay_token=token,
        witness_digest=witness_digest,
    )
    cohort_def = {
        "query": "prior-auth specialty drug cohort",
        "strata": ["payer", "age_band", "service_line"],
        "denominator_rule": "submitted prior-auth requests with complete eligibility record",
    }
    cd = cohort_digest(cohort_def)
    compat_manifest = manifest(
        manifest_id="run_compat_1",
        created_at=TIMESTAMP,
        artifacts=artifacts,
        cohort_digest_value=cd,
        denial_rate=0.08,
        calibration_ece=0.04,
        abstention_rate=0.02,
        lease_expires_at="2027-01-31T00:00:00Z",
        lease_basis="payer_update_cadence",
        quarantine_target="deterministic_fallback",
        state="ACTIVE",
    )
    expected = {
        "schema_version": "cce/0.1",
        "algorithm": "sha256",
        "canonicalization": "sorted-keys-utf8-no-whitespace",
        "digests": {
            "cce_case": digest_obj(cce_case_doc),
            "tear_receipt_payload": tear_receipt["seal"]["sha256"],
            "witness": witness_digest,
            "artifacts": artifacts,
        },
        "replay_token": token,
        "enforcement_mode": "observed_only",
    }
    write("compat-pass/cce-case.json", cce_case_doc)
    write("compat-pass/tear-receipt.json", tear_receipt)
    write("compat-pass/run-manifest.json", compat_manifest)
    write("compat-pass/expected-digests.json", expected)

    # diff-threshold-breach ───────────────────────────────────────────────
    before_artifacts = {
        "model_digest": artifacts["model_digest"],
        "prompt_hash": digest_obj({"prompt": "compat-bmi-prompt-v1"}),
        "policy_hash": digest_obj({"rule_id": "bmi", "rule_version": "1.0.0", "policy": "v1"}),
        "payer_table_hash": artifacts["payer_table_hash"],
    }
    after_artifacts = {
        "model_digest": artifacts["model_digest"],
        "prompt_hash": digest_obj({"prompt": "compat-bmi-prompt-v2"}),
        "policy_hash": digest_obj({"rule_id": "bmi", "rule_version": "1.0.0", "policy": "v2"}),
        "payer_table_hash": artifacts["payer_table_hash"],
    }
    before = manifest(
        manifest_id="run_compat_before",
        created_at="2026-12-20T00:00:00Z",
        artifacts=before_artifacts,
        cohort_digest_value=cd,
        denial_rate=0.08,
        calibration_ece=0.04,
        abstention_rate=0.02,
        lease_expires_at="2027-01-31T00:00:00Z",
        lease_basis="payer_update_cadence",
        quarantine_target="deterministic_fallback",
        state="ACTIVE",
    )
    after = manifest(
        manifest_id="run_compat_after",
        created_at=TIMESTAMP,
        artifacts=after_artifacts,
        cohort_digest_value=cd,
        denial_rate=0.13,
        calibration_ece=0.06,
        abstention_rate=0.025,
        lease_expires_at="2027-01-31T00:00:00Z",
        lease_basis="payer_update_cadence",
        quarantine_target="deterministic_fallback",
        state="ACTIVE",
    )
    cohort_delta = {
        "schema_version": "cce/0.1",
        "cohort_definition": cohort_def,
        "cohort_digest": cd,
        "sample_size": 1200,
        "denial_rate_before": 0.08,
        "denial_rate_after": 0.13,
        "denial_rate_delta": 0.05,
        "calibration_ece_before": 0.04,
        "calibration_ece_after": 0.06,
        "threshold_breached": "denial_rate_delta > +0.04",
    }
    diff = emit_diff_receipt(
        before,
        after,
        trigger="threshold_crossed",
        enforcement_mode="observed_only",
        action_taken="quarantine_recommended",
        recommended_action="deterministic_fallback",
        approver="clinical-steward@example.org",
        threshold_breached="denial_rate_delta > +0.04",
        generated_at=TIMESTAMP,
        replay_token=token,
    )
    write("diff-threshold-breach/manifest.before.json", before)
    write("diff-threshold-breach/manifest.after.json", after)
    write("diff-threshold-breach/cohort-delta.json", cohort_delta)
    write("diff-threshold-breach/diff-receipt.json", diff)

    # break-glass-valid ───────────────────────────────────────────────────
    bg_valid = emit_diff_receipt(
        before,
        after,
        trigger="manual_audit",
        enforcement_mode="observed_only",
        action_taken="break_glass_override",
        recommended_action="none",
        approver="clinical-steward@example.org",
        break_glass={
            "actor": "clinical-steward@example.org",
            "reason": "urgent patient-safety review during outage",
            "capa_ticket": "CAPA-2026-001",
            "expires_at": "2026-12-31T00:00:00Z",
        },
        generated_at=TIMESTAMP,
        replay_token=token,
    )
    write("break-glass-valid/diff-receipt.json", bg_valid)

    # break-glass-invalid-missing-capa ────────────────────────────────────
    bg_invalid = emit_diff_receipt(
        before,
        after,
        trigger="manual_audit",
        enforcement_mode="observed_only",
        action_taken="break_glass_override",
        recommended_action="none",
        approver="clinical-steward@example.org",
        break_glass={
            "actor": "clinical-steward@example.org",
            "reason": "urgent patient-safety review during outage",
            "expires_at": "2026-12-31T00:00:00Z",
        },
        generated_at=TIMESTAMP,
        replay_token=token,
    )
    write("break-glass-invalid-missing-capa/diff-receipt.json", bg_invalid)

    # lease-expired-warning ───────────────────────────────────────────────
    lease_expired = manifest(
        manifest_id="run_compat_lease_expired",
        created_at="2026-11-01T00:00:00Z",
        artifacts=after_artifacts,
        cohort_digest_value=cd,
        denial_rate=0.09,
        calibration_ece=0.045,
        abstention_rate=0.02,
        lease_expires_at="2026-12-01T00:00:00Z",
        lease_basis="calendar_review",
        quarantine_target="manual_queue",
        state="LEASE_EXPIRED",
        sample_size=500,
    )
    write("lease-expired-warning/run-manifest.json", lease_expired)

    # Mirror the contrast bundle into examples/green-ci-red-cohort/.
    ex = ROOT / "examples" / "green-ci-red-cohort"
    ex.mkdir(parents=True, exist_ok=True)
    (ex / "ci-report.json").write_text(
        json.dumps(
            {
                "schema_version": "cce/0.1",
                "status": "pass",
                "checked_at": TIMESTAMP,
                "checks": [
                    {"name": "unit", "status": "pass"},
                    {"name": "schema", "status": "pass"},
                    {"name": "golden_prompts", "status": "pass"},
                ],
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    (ex / "cohort-metrics.json").write_text(
        json.dumps(
            {
                "schema_version": "cce/0.1",
                "cohort_definition": cohort_def,
                "cohort_digest": cd,
                "sample_size": 1200,
                "denial_rate_before": 0.08,
                "denial_rate_after": 0.13,
                "denial_rate_delta": 0.05,
                "calibration_ece_before": 0.04,
                "calibration_ece_after": 0.06,
                "threshold_breached": "denial_rate_delta > +0.04",
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    for name in ("manifest.before.json", "manifest.after.json", "diff-receipt.json", "trace-hc-01.json"):
        src = OUT / "diff-threshold-breach" / name
        if src.exists():
            (ex / name).write_text(src.read_text(encoding="utf-8"), encoding="utf-8")

    print(f"wrote compat fixtures to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
