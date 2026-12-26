"""Inspect AI scorer that grades a clinical calculation with CCE evidence.

The pure function ``score_calculation`` has no Inspect dependency and can be
used from any harness. The ``cce_scorer`` factory is defined when the optional
``inspect-ai`` package is installed.

Expected model output (JSON)::

    {"outputs": [{"name": "bmi", "value": "22.9", "unit": "kg/m2"}]}

Sample metadata must contain ``rule_id`` and ``inputs`` (the CCE case inputs).
"""

from __future__ import annotations

import json
import re
from typing import Any

from cce.engine import build_record

_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL | re.IGNORECASE)


def parse_candidate_json(text: str) -> dict | None:
    """Extract a candidate object from model text. Returns None if unparseable."""
    if not isinstance(text, str):
        return None
    candidates = [text.strip()]
    for match in _FENCE_RE.finditer(text):
        candidates.insert(0, match.group(1).strip())
    for raw in candidates:
        if not raw:
            continue
        try:
            obj = json.loads(raw)
        except Exception:
            # Try the outermost {...} span.
            start = raw.find("{")
            end = raw.rfind("}")
            if start == -1 or end <= start:
                continue
            try:
                obj = json.loads(raw[start : end + 1])
            except Exception:
                continue
        if isinstance(obj, dict):
            return obj
    return None


def score_calculation(
    rule_id: str,
    inputs: list[dict],
    candidate_outputs: list[dict] | None,
    case_id: str = "inspect-sample",
    candidate_id: str = "model-output",
    seed: int = 0,
) -> dict:
    """Grade a candidate calculation and return a plain dict.

    Returns ``{"value": 1.0|0.0, "status": ..., "reason_codes": [...],
    "explanation": ..., "record": <full CCE record>}``.
    """
    case = {
        "schema_version": "cce/0.1",
        "case_id": case_id,
        "rule_id": rule_id,
        "inputs": inputs,
        "seed": seed,
    }
    candidate = {
        "schema_version": "cce/0.1",
        "candidate_id": candidate_id,
        "rule_id": rule_id,
        "outputs": candidate_outputs if isinstance(candidate_outputs, list) else [],
        "source": "inspect_ai",
    }
    record = build_record(case, candidate)
    verdict = record["verdict"]
    passed = verdict["status"] == "pass"
    return {
        "value": 1.0 if passed else 0.0,
        "status": verdict["status"],
        "reason_codes": verdict["reason_codes"],
        "explanation": verdict["explanation"],
        "record": record,
    }


def score_model_text(
    rule_id: str,
    inputs: list[dict],
    model_text: str,
    case_id: str = "inspect-sample",
) -> dict:
    """Parse model text as candidate JSON and grade it."""
    parsed = parse_candidate_json(model_text)
    if parsed is None:
        # Unparseable output is a failing candidate with an invalid value.
        case = {
            "schema_version": "cce/0.1",
            "case_id": case_id,
            "rule_id": rule_id,
            "inputs": inputs,
            "seed": 0,
        }
        candidate = {
            "schema_version": "cce/0.1",
            "candidate_id": "model-output",
            "rule_id": rule_id,
            "outputs": [],
            "source": "inspect_ai",
        }
        record = build_record(case, candidate)
        return {
            "value": 0.0,
            "status": record["verdict"]["status"],
            "reason_codes": ["invalid_value"],
            "explanation": "model output was not parseable JSON",
            "record": record,
        }
    outputs = parsed.get("outputs") if isinstance(parsed.get("outputs"), list) else []
    return score_calculation(rule_id, inputs, outputs, case_id=case_id)


try:  # Optional dependency: keep the module importable without inspect-ai.
    from inspect_ai.scorer import Score, Scorer, Target, accuracy, scorer, stderr
    from inspect_ai.solver import TaskState

    _HAS_INSPECT = True
except Exception:  # pragma: no cover - exercised only when inspect-ai is absent
    _HAS_INSPECT = False


if _HAS_INSPECT:

    @scorer(metrics=[accuracy(), stderr()])
    def cce_scorer() -> Scorer:
        """Inspect AI scorer returning 1.0 for a verified calculation, else 0.0."""

        async def score(state: TaskState, target: Target) -> Score:
            metadata: dict[str, Any] = dict(state.metadata or {})
            rule_id = metadata.get("rule_id")
            inputs = metadata.get("inputs")
            if not isinstance(rule_id, str) or not isinstance(inputs, list):
                return Score(
                    value=0.0,
                    explanation="sample metadata must include rule_id and inputs",
                    metadata={"error": "missing_metadata"},
                )
            text = state.output.completion if state.output is not None else ""
            result = score_model_text(
                rule_id=rule_id,
                inputs=inputs,
                model_text=text,
                case_id=str(state.sample_id or "inspect-sample"),
            )
            record = result["record"]
            return Score(
                value=result["value"],
                answer=text,
                explanation=result["explanation"],
                metadata={
                    "status": result["status"],
                    "reason_codes": result["reason_codes"],
                    "verdict": record["verdict"],
                    "witness": record.get("witness"),
                    "provenance": record["provenance"],
                },
            )

        return score


def build_prompt(rule_spec: dict, inputs: list[dict]) -> str:
    """Build a minimal prompt asking a model for candidate JSON."""
    lines = [
        f"Compute {rule_spec.get('title', rule_spec.get('rule_id'))}.",
        f"Formula: {rule_spec.get('formula')}",
        "Inputs:",
    ]
    for item in inputs:
        unit = f" {item['unit']}" if item.get("unit") else ""
        lines.append(f"- {item['name']} = {item['value']}{unit}")
    lines.append("Reply with JSON only: {\"outputs\":[{\"name\":...,\"value\":...,\"unit\":...}]}")
    return "\n".join(lines)
