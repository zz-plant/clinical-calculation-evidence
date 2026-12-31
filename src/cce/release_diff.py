"""Compare a baseline rule manifest and saved replay tokens against the current rule core.

Helps release owners answer two distinct upgrade questions before deploying a new
CCE package or rule manifest:
1. Which rule versions or canonical digests changed (added, removed, rotated)?
2. Which previously recorded `cce1_` replay tokens still replay cleanly versus
   rejecting with `rule_version_mismatch`?
"""

from __future__ import annotations

from typing import Any

from .engine import decode_replay_token, replay_token
from .identity import SCHEMA_VERSION, TOOLCHAIN_DIGEST, VERSION
from .rules import Rule, list_rules


def _index_manifest(manifest: dict[str, Any]) -> dict[str, dict[str, str]]:
    if not isinstance(manifest, dict) or not isinstance(manifest.get("rules"), list):
        raise ValueError("baseline manifest must be a JSON object with a 'rules' list")
    indexed: dict[str, dict[str, str]] = {}
    for entry in manifest["rules"]:
        if not isinstance(entry, dict) or not isinstance(entry.get("rule_id"), str):
            raise ValueError("each baseline manifest rule must include a string 'rule_id'")
        indexed[entry["rule_id"]] = {
            "rule_version": str(entry.get("rule_version", "")),
            "rule_digest": str(entry.get("rule_digest", "")),
        }
    return indexed


def _index_current(rules: list[Rule]) -> dict[str, dict[str, str]]:
    return {
        r.id: {
            "rule_version": r.version,
            "rule_digest": r.digest(),
        }
        for r in rules
    }


def check_replay_tokens(tokens: list[str]) -> list[dict[str, Any]]:
    """Re-execute saved `cce1_` replay tokens against the current rule core."""
    results: list[dict[str, Any]] = []
    for idx, raw in enumerate(tokens):
        token = raw.strip()
        if not token:
            continue
        decoded_rule = None
        decoded_digest = None
        try:
            payload = decode_replay_token(token)
            decoded_rule = payload.get("r")
            decoded_digest = payload.get("d")
        except ValueError:
            pass

        replayed = replay_token(token)
        if isinstance(replayed, dict) and "verdict" in replayed:
            verdict = replayed["verdict"]
            results.append(
                {
                    "index": idx,
                    "rule_id": verdict.get("rule_id") or decoded_rule,
                    "token_rule_digest": decoded_digest,
                    "current_rule_digest": verdict.get("rule_digest"),
                    "accepted": True,
                    "status": verdict.get("status"),
                    "reason_codes": verdict.get("reason_codes", []),
                }
            )
        else:
            results.append(
                {
                    "index": idx,
                    "rule_id": (replayed.get("rule_id") if isinstance(replayed, dict) else None) or decoded_rule,
                    "token_rule_digest": decoded_digest,
                    "current_rule_digest": replayed.get("rule_digest") if isinstance(replayed, dict) else None,
                    "accepted": False,
                    "status": replayed.get("status") if isinstance(replayed, dict) else "error",
                    "reason_codes": replayed.get("reason_codes", []) if isinstance(replayed, dict) else ["error"],
                    "explanation": replayed.get("explanation") if isinstance(replayed, dict) else None,
                }
            )
    return results


def diff_rule_manifests(
    baseline_manifest: dict[str, Any],
    *,
    current_rules: list[Rule] | None = None,
    tokens: list[str] | None = None,
) -> dict[str, Any]:
    """Compare *baseline_manifest* against the installed rule core and optional replay tokens."""
    baseline = _index_manifest(baseline_manifest)
    current = _index_current(list_rules() if current_rules is None else current_rules)

    unchanged: list[str] = []
    rotated: list[dict[str, Any]] = []
    added: list[dict[str, Any]] = []
    removed: list[dict[str, Any]] = []

    for rule_id in sorted(set(baseline) | set(current)):
        in_base = rule_id in baseline
        in_curr = rule_id in current
        if in_base and not in_curr:
            removed.append(
                {
                    "rule_id": rule_id,
                    "baseline_version": baseline[rule_id]["rule_version"],
                    "baseline_digest": baseline[rule_id]["rule_digest"],
                    "replay_compatible": False,
                }
            )
        elif in_curr and not in_base:
            added.append(
                {
                    "rule_id": rule_id,
                    "current_version": current[rule_id]["rule_version"],
                    "current_digest": current[rule_id]["rule_digest"],
                }
            )
        else:
            b = baseline[rule_id]
            c = current[rule_id]
            if b["rule_digest"] == c["rule_digest"] and b["rule_version"] == c["rule_version"]:
                unchanged.append(rule_id)
            else:
                rotated.append(
                    {
                        "rule_id": rule_id,
                        "baseline_version": b["rule_version"],
                        "current_version": c["rule_version"],
                        "baseline_digest": b["rule_digest"],
                        "current_digest": c["rule_digest"],
                        "digest_changed": b["rule_digest"] != c["rule_digest"],
                        "replay_compatible": b["rule_digest"] == c["rule_digest"],
                    }
                )

    token_results = check_replay_tokens(tokens) if tokens else []
    tokens_accepted = sum(1 for r in token_results if r["accepted"])
    tokens_rejected = len(token_results) - tokens_accepted

    return {
        "schema_version": SCHEMA_VERSION,
        "package_version": VERSION,
        "toolchain_digest": TOOLCHAIN_DIGEST,
        "summary": {
            "baseline_rules": len(baseline),
            "current_rules": len(current),
            "unchanged": len(unchanged),
            "rotated": len(rotated),
            "added": len(added),
            "removed": len(removed),
            "has_breaking_replay_changes": bool(removed or any(not r["replay_compatible"] for r in rotated)),
            "tokens_checked": len(token_results),
            "tokens_accepted": tokens_accepted,
            "tokens_rejected": tokens_rejected,
        },
        "unchanged": unchanged,
        "rotated": rotated,
        "added": added,
        "removed": removed,
        "tokens": token_results,
    }
