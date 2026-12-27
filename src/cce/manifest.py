"""RunManifest and DiffReceipt: declarative custody metadata plus diff evidence.

The seal reuses CCE's canonical JSON and full 256-bit SHA-256 digest. ed25519
signatures are optional; when present the signature covers the seal string.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

from .canonical import digest_obj

SCHEMA_VERSION = "cce/0.1"
DIGEST_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
REPLAY_RE = re.compile(r"^(cce1_|tpbt2_)")
ARTIFACT_KEYS = (
    "model_digest",
    "prompt_hash",
    "policy_hash",
    "payer_table_hash",
    "retrieval_index_hash",
)


def _schema_path() -> Path:
    here = Path(__file__).resolve()
    candidates = [
        here.parent.parent.parent / "schema" / "run-and-diff-receipt.schema.json",
        Path(sys.prefix) / "share" / "cce" / "schema" / "run-and-diff-receipt.schema.json",
    ]
    for path in candidates:
        if path.exists():
            return path
    return candidates[0]


def load_schema() -> dict:
    return json.loads(_schema_path().read_text(encoding="utf-8"))


def canonical_payload(doc: dict) -> dict:
    """The signed projection: every field except ``seal``."""
    return {k: v for k, v in doc.items() if k != "seal"}


def manifest_digest(doc: dict) -> str:
    """Digest of the full canonical document (including its seal)."""
    return digest_obj(doc)


def cohort_digest(definition: dict) -> str:
    """Digest of a cohort definition (query/strata + denominator rules; no PHI)."""
    return digest_obj(definition)


def _sign(seal_sha: str, private_key_pem: str) -> str:
    try:
        from cryptography.hazmat.primitives import serialization
    except Exception as exc:  # pragma: no cover - optional dependency
        raise RuntimeError("ed25519 signing requires the optional 'cryptography' package") from exc
    key = serialization.load_pem_private_key(private_key_pem.encode(), password=None)
    import base64

    return base64.b64encode(key.sign(seal_sha.encode())).decode()


def seal_document(
    doc: dict,
    *,
    replay_token: str | None = None,
    witness_digest: str | None = None,
    private_key_pem: str | None = None,
) -> dict:
    """Return a copy of *doc* with a fresh seal over the canonical payload."""
    out = dict(doc)
    out.pop("seal", None)
    seal: dict[str, Any] = {"sha256": digest_obj(canonical_payload(out))}
    if replay_token:
        seal["replay_token"] = replay_token
    if witness_digest:
        seal["witness_digest"] = witness_digest
    if private_key_pem:
        seal["ed25519_sig"] = _sign(seal["sha256"], private_key_pem)
    out["seal"] = seal
    return out


def schema_errors(doc: dict) -> list[str]:
    try:
        from jsonschema import Draft202012Validator
    except Exception:  # pragma: no cover - jsonschema is a dev dependency
        return []
    validator = Draft202012Validator(load_schema())
    errors = []
    for err in sorted(validator.iter_errors(doc), key=lambda e: list(e.path)):
        path = ".".join(str(p) for p in err.path) or "<root>"
        errors.append(f"schema: {path}: {err.message}")
    return errors


def _seal_errors(doc: dict) -> list[str]:
    errors: list[str] = []
    seal = doc.get("seal")
    if not isinstance(seal, dict):
        return ["missing seal"]
    expected = digest_obj(canonical_payload(doc))
    if seal.get("sha256") != expected:
        errors.append("seal.sha256 does not match canonical payload")
    for key in ("sha256", "witness_digest"):
        value = seal.get(key)
        if value is not None and (not isinstance(value, str) or not DIGEST_RE.match(value)):
            errors.append(f"seal.{key} is not a lowercase sha256 digest")
    token = seal.get("replay_token")
    if token is not None and (not isinstance(token, str) or not REPLAY_RE.match(token)):
        errors.append("seal.replay_token must start with cce1_ or tpbt2_")
    return errors


def _replay_errors(token: str) -> list[str]:
    if not token.startswith("cce1_"):
        return []
    from .engine import replay_token as replay

    result = replay(token)
    status = result.get("verdict", {}).get("status") if isinstance(result.get("verdict"), dict) else result.get("status")
    if status == "error":
        return [f"seal.replay_token does not replay: {result.get('explanation', 'error')}"]
    return []


def verify_run_manifest(doc: dict, *, strict: bool = False) -> dict:
    errors = schema_errors(doc) + _seal_errors(doc)
    warnings: list[str] = []
    custody = doc.get("custody") if isinstance(doc.get("custody"), dict) else {}
    artifacts = doc.get("artifacts") if isinstance(doc.get("artifacts"), dict) else {}
    if (
        doc.get("risk_class") == "clinical"
        and custody.get("lease_basis") == "calendar_review"
        and artifacts.get("payer_table_hash")
    ):
        warnings.append(
            "static_crosswalk_calendar_review: clinical artifact uses calendar_review with a payer table; tie the lease to empirical volatility"
        )
    if custody.get("state") == "LEASE_EXPIRED":
        warnings.append(
            "lease_expired: state is LEASE_EXPIRED; this manifest is declarative and does not enforce runtime quarantine"
        )
    return {
        "kind": "run_manifest",
        "valid": not errors,
        "strict_ok": not errors and not warnings,
        "errors": errors,
        "warnings": warnings,
    }


def verify_diff_receipt(
    doc: dict,
    *,
    before: dict | None = None,
    after: dict | None = None,
    strict: bool = False,
    require_heavy: bool = False,
) -> dict:
    errors = schema_errors(doc) + _seal_errors(doc)
    warnings: list[str] = []
    transition = doc.get("custody_transition") if isinstance(doc.get("custody_transition"), dict) else {}
    action = transition.get("action_taken")
    break_glass = doc.get("break_glass")
    skip_heavy = doc.get("risk_class") == "non_clinical" and not require_heavy
    if skip_heavy:
        warnings.append("heavy_checks_skipped: non_clinical receipt; replay/diff gates skipped")

    if action == "break_glass_override":
        if not isinstance(break_glass, dict):
            errors.append("break_glass_override requires break_glass")
        else:
            for field in ("actor", "reason", "capa_ticket", "expires_at"):
                value = break_glass.get(field)
                if not isinstance(value, str) or not value.strip():
                    errors.append(f"break_glass.{field} is required for break_glass_override")
    elif break_glass is not None:
        errors.append("break_glass is only allowed when action_taken is break_glass_override")

    diffs = doc.get("diffs") if isinstance(doc.get("diffs"), dict) else {}
    metrics = diffs.get("metrics_delta") if isinstance(diffs.get("metrics_delta"), dict) else {}
    if (
        not skip_heavy
        and doc.get("trigger") == "threshold_crossed"
        and not metrics.get("threshold_breached")
    ):
        errors.append("metrics_delta.threshold_breached is required when trigger is threshold_crossed")

    seal = doc.get("seal") if isinstance(doc.get("seal"), dict) else {}
    token = seal.get("replay_token")
    if token and not skip_heavy:
        errors.extend(_replay_errors(token))

    if before is not None:
        if doc.get("before_manifest_digest") != manifest_digest(before):
            errors.append("before_manifest_digest does not match before manifest")
    if after is not None:
        if doc.get("after_manifest_digest") != manifest_digest(after):
            errors.append("after_manifest_digest does not match after manifest")
        after_cohort = (after.get("cohort_summary") or {}).get("cohort_digest")
        if diffs.get("cohort_digest") != after_cohort:
            errors.append("diffs.cohort_digest does not match after manifest cohort_digest")
    if before is not None and after is not None:
        before_art = before.get("artifacts") if isinstance(before.get("artifacts"), dict) else {}
        after_art = after.get("artifacts") if isinstance(after.get("artifacts"), dict) else {}
        changed = sorted(
            key
            for key in set(before_art) | set(after_art)
            if before_art.get(key) != after_art.get(key)
        )
        claimed = diffs.get("artifacts_changed") if isinstance(diffs.get("artifacts_changed"), list) else []
        if sorted(claimed) != changed:
            errors.append(f"diffs.artifacts_changed {claimed} does not match computed {changed}")

    return {
        "kind": "diff_receipt",
        "valid": not errors,
        "strict_ok": not errors and not warnings,
        "errors": errors,
        "warnings": warnings,
        "heavy_checks_skipped": skip_heavy,
    }


def emit_diff_receipt(
    before: dict,
    after: dict,
    *,
    trigger: str,
    enforcement_mode: str = "observed_only",
    action_taken: str = "quarantine_recommended",
    recommended_action: str | None = None,
    approver: str | None = None,
    break_glass: dict | None = None,
    threshold_breached: str | None = None,
    generated_at: str = "2026-12-26T00:00:00Z",
    replay_token: str | None = None,
) -> dict:
    before_art = before.get("artifacts") if isinstance(before.get("artifacts"), dict) else {}
    after_art = after.get("artifacts") if isinstance(after.get("artifacts"), dict) else {}
    changed = sorted(
        key for key in set(before_art) | set(after_art) if before_art.get(key) != after_art.get(key)
    )
    before_cohort = before.get("cohort_summary") if isinstance(before.get("cohort_summary"), dict) else {}
    after_cohort = after.get("cohort_summary") if isinstance(after.get("cohort_summary"), dict) else {}
    metrics_delta: dict[str, float] = {}
    for key in ("denial_rate", "calibration_ece", "abstention_rate"):
        b = before_cohort.get(key)
        a = after_cohort.get(key)
        if isinstance(a, (int, float)) and isinstance(b, (int, float)):
            metrics_delta[f"{key}_delta"] = round(float(a) - float(b), 6)
    if threshold_breached:
        metrics_delta["threshold_breached"] = threshold_breached
    before_custody = before.get("custody") if isinstance(before.get("custody"), dict) else {}
    after_custody = after.get("custody") if isinstance(after.get("custody"), dict) else {}
    if recommended_action is None:
        recommended_action = (
            after_custody.get("quarantine_target", "none")
            if action_taken == "quarantine_recommended"
            else "none"
        )
    transition: dict[str, Any] = {
        "from_state": before_custody.get("state"),
        "to_state": after_custody.get("state"),
        "recommended_action": recommended_action,
        "action_taken": action_taken,
    }
    if approver:
        transition["approver"] = approver
    base: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "id": "",
        "generated_at": generated_at,
        "risk_class": after.get("risk_class"),
        "trigger": trigger,
        "enforcement_mode": enforcement_mode,
        "before_manifest_digest": manifest_digest(before),
        "after_manifest_digest": manifest_digest(after),
        "diffs": {
            "artifacts_changed": changed,
            "cohort_digest": after_cohort.get("cohort_digest"),
            "metrics_delta": metrics_delta,
        },
        "custody_transition": transition,
    }
    if break_glass is not None:
        base["break_glass"] = break_glass
    base["id"] = "dr_" + digest_obj(base)[7:19]
    return seal_document(base, replay_token=replay_token)
