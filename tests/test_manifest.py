import copy
import json
from pathlib import Path

from cce.canonical import digest_obj
from cce.compat import verify_fixtures
from cce.manifest import (
    canonical_payload,
    cohort_digest,
    emit_diff_receipt,
    manifest_digest,
    seal_document,
    verify_diff_receipt,
    verify_run_manifest,
)

ROOT = Path(__file__).resolve().parent.parent
FIX = ROOT / "contracts" / "fixtures" / "v1"


def _load(rel):
    return json.loads((FIX / rel).read_text())


def test_compat_fixtures_pass():
    result = verify_fixtures(FIX)
    assert result["status"] == "pass", result["failures"]
    assert len(result["checks"]) >= 40


def test_manifest_seal_and_tamper():
    manifest = _load("compat-pass/run-manifest.json")
    assert verify_run_manifest(manifest)["valid"]
    assert manifest["seal"]["sha256"] == digest_obj(canonical_payload(manifest))
    mutated = copy.deepcopy(manifest)
    mutated["custody"]["stewards"]["clinical"] += " "
    result = verify_run_manifest(mutated)
    assert not result["valid"]
    assert any("seal" in e for e in result["errors"])


def test_lease_expired_warning_is_non_blocking():
    manifest = _load("lease-expired-warning/run-manifest.json")
    result = verify_run_manifest(manifest)
    assert result["valid"]
    assert not result["strict_ok"]
    assert any("static_crosswalk_calendar_review" in w for w in result["warnings"])
    assert any("lease_expired" in w for w in result["warnings"])
    strict = verify_run_manifest(manifest, strict=True)
    assert strict["valid"] and not strict["strict_ok"]


def test_diff_receipt_binding_and_tamper():
    before = _load("diff-threshold-breach/manifest.before.json")
    after = _load("diff-threshold-breach/manifest.after.json")
    diff = _load("diff-threshold-breach/diff-receipt.json")
    assert verify_diff_receipt(diff, before=before, after=after)["valid"]
    assert diff["before_manifest_digest"] == manifest_digest(before)
    assert diff["after_manifest_digest"] == manifest_digest(after)
    assert diff["diffs"]["threshold_breached"] if "threshold_breached" in diff["diffs"] else diff["diffs"]["metrics_delta"]["threshold_breached"]

    swapped = copy.deepcopy(diff)
    swapped["after_manifest_digest"] = before["cohort_summary"]["cohort_digest"]
    assert not verify_diff_receipt(swapped, before=before, after=after)["valid"]

    missing = copy.deepcopy(diff)
    del missing["diffs"]["metrics_delta"]["threshold_breached"]
    missing = seal_document(missing)
    result = verify_diff_receipt(missing, before=before, after=after)
    assert not result["valid"]
    assert any("threshold_breached" in e for e in result["errors"])


def test_break_glass_rules():
    valid = _load("break-glass-valid/diff-receipt.json")
    assert verify_diff_receipt(valid)["valid"]
    assert valid["custody_transition"]["action_taken"] == "break_glass_override"

    invalid = _load("break-glass-invalid-missing-capa/diff-receipt.json")
    result = verify_diff_receipt(invalid)
    assert not result["valid"]
    assert any("capa_ticket" in e for e in result["errors"])


def test_non_clinical_skips_heavy_checks_unless_required():
    before = _load("diff-threshold-breach/manifest.before.json")
    after = _load("diff-threshold-breach/manifest.after.json")
    before["risk_class"] = "non_clinical"
    after["risk_class"] = "non_clinical"
    before = seal_document(before)
    after = seal_document(after)
    diff = emit_diff_receipt(before, after, trigger="threshold_crossed", action_taken="none", recommended_action="none")
    result = verify_diff_receipt(diff, before=before, after=after)
    assert result["valid"], result["errors"]
    assert result["heavy_checks_skipped"]
    heavy = verify_diff_receipt(diff, before=before, after=after, require_heavy=True)
    assert not heavy["valid"]
    assert any("threshold_breached" in e for e in heavy["errors"])


def test_cohort_digest_is_definition_bound_not_phi():
    definition = {
        "query": "prior-auth specialty drug cohort",
        "strata": ["payer", "age_band"],
        "denominator_rule": "submitted prior-auth requests",
    }
    assert cohort_digest(definition) == digest_obj(definition)
    changed = dict(definition, strata=["payer", "age_band", "service_line"])
    assert cohort_digest(definition) != cohort_digest(changed)
