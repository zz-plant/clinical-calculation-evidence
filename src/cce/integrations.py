"""Zero-dependency modern integrations for CCE: SARIF 2.1.0, OpenTelemetry GenAI
span attributes, and OpenAI / Anthropic tool-calling schemas + dispatcher.
"""

from __future__ import annotations

import json
from typing import Any

from .identity import VERSION
from .mcp import TOOLS, call_tool


def record_to_sarif(records: dict[str, Any] | list[dict[str, Any]]) -> dict[str, Any]:
    """Convert one or more CCE evidence records into a SARIF 2.1.0 log for
    GitHub Code Scanning and CI quality gates.
    """
    items = [records] if isinstance(records, dict) else list(records)
    rules_by_id: dict[str, dict[str, Any]] = {}
    results: list[dict[str, Any]] = []

    for rec in items:
        verdict = rec.get("verdict") if isinstance(rec, dict) else None
        case = rec.get("case") if isinstance(rec, dict) else None
        if not isinstance(verdict, dict) or not isinstance(case, dict):
            continue
        rule_id = str(case.get("rule_id") or "unknown_rule")
        if rule_id not in rules_by_id:
            rules_by_id[rule_id] = {
                "id": rule_id,
                "name": rule_id,
                "shortDescription": {"text": f"CCE clinical calculation rule: {rule_id}"},
                "defaultConfiguration": {"level": "error"},
                "properties": {
                    "ruleVersion": verdict.get("rule_version"),
                    "ruleDigest": verdict.get("rule_digest"),
                },
            }

        status = verdict.get("status")
        if status == "pass":
            continue

        reason_codes = verdict.get("reason_codes", [])
        explanation = verdict.get("explanation") or f"{rule_id} failed ({', '.join(reason_codes)})"
        witness = rec.get("witness") if isinstance(rec.get("witness"), dict) else {}
        results.append(
            {
                "ruleId": rule_id,
                "level": "error" if status in ("fail", "error") else "warning",
                "message": {"text": explanation},
                "locations": [
                    {
                        "logicalLocations": [
                            {
                                "name": rule_id,
                                "fullyQualifiedName": f"cce/{rule_id}",
                                "kind": "clinical-calculation",
                            }
                        ]
                    }
                ],
                "properties": {
                    "status": status,
                    "reasonCodes": reason_codes,
                    "expected": verdict.get("expected"),
                    "candidate": (rec.get("candidate") or {}).get("outputs"),
                    "ruleDigest": verdict.get("rule_digest"),
                    **({"replayToken": witness["replay_token"]} if "replay_token" in witness else {}),
                },
            }
        )

    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "clinical-calculation-evidence",
                        "version": VERSION,
                        "informationUri": "https://github.com/zz-plant/clinical-calculation-evidence",
                        "rules": list(rules_by_id.values()),
                    }
                },
                "results": results,
            }
        ],
    }


def to_otel_attributes(record: dict[str, Any]) -> dict[str, Any]:
    """Extract flat OpenTelemetry GenAI + CCE span attributes from an evidence
    record, ready for `span.set_attributes(...)` in OTel, Langfuse, Arize
    Phoenix, or Datadog. Contains zero raw patient identifiers.
    """
    case = record.get("case") if isinstance(record.get("case"), dict) else {}
    verdict = record.get("verdict") if isinstance(record.get("verdict"), dict) else {}
    witness = record.get("witness") if isinstance(record.get("witness"), dict) else {}
    provenance = record.get("provenance") if isinstance(record.get("provenance"), dict) else {}

    attrs: dict[str, Any] = {
        "gen_ai.operation.name": "evaluate_clinical_calculation",
        "cce.schema_version": str(record.get("schema_version", "")),
        "cce.rule.id": str(case.get("rule_id", "")),
        "cce.rule.version": str(verdict.get("rule_version", "")),
        "cce.rule.digest": str(verdict.get("rule_digest", "")),
        "cce.verdict.status": str(verdict.get("status", "")),
        "cce.verdict.reason_codes": ",".join(str(c) for c in verdict.get("reason_codes", [])),
        "cce.verdict.passed": verdict.get("status") == "pass",
    }
    if provenance.get("verdict_digest"):
        attrs["cce.provenance.verdict_digest"] = str(provenance["verdict_digest"])
    if witness.get("kind"):
        attrs["cce.witness.kind"] = str(witness["kind"])
    if witness.get("replay_token"):
        attrs["cce.witness.replay_token"] = str(witness["replay_token"])
    return attrs


def openai_tools() -> list[dict[str, Any]]:
    """Return CCE tools formatted for OpenAI Chat Completions / Responses API."""
    return [
        {
            "type": "function",
            "function": {
                "name": tool["name"],
                "description": tool["description"],
                "parameters": tool["inputSchema"],
            },
        }
        for tool in TOOLS
    ]


def anthropic_tools() -> list[dict[str, Any]]:
    """Return CCE tools formatted for the Anthropic Messages API."""
    return [
        {
            "name": tool["name"],
            "description": tool["description"],
            "input_schema": tool["inputSchema"],
        }
        for tool in TOOLS
    ]


def dispatch_tool_call(name: str, arguments: str | dict[str, Any]) -> dict[str, Any]:
    """Dispatch an OpenAI/Anthropic/MCP tool call directly to CCE."""
    parsed = json.loads(arguments) if isinstance(arguments, str) else arguments
    if not isinstance(parsed, dict):
        return {"status": "invalid", "error": "tool arguments must be a JSON object"}
    return call_tool(name, parsed)
