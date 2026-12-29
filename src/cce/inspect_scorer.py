"""Inspect AI scorer that grades a clinical calculation with CCE evidence.

The pure function ``score_calculation`` has no Inspect dependency and can be
used from any harness. The ``cce_scorer`` factory is defined when the optional
``inspect-ai`` package is installed and registered via the ``inspect_ai``
package entry point.

Expected model output (JSON)::

    {"outputs": [{"name": "bmi", "value": "22.9", "unit": "kg/m2"}]}

Sample metadata must contain ``rule_id`` and ``inputs`` (the CCE case inputs).
"""

from __future__ import annotations

import json
import re
from typing import Any

from cce.engine import build_record, evaluate_rule
from cce.mathx import parse_decimal, round_decimal
from cce.rules import get_rule
from cce.units import convert, known_unit

# Spellings models use for a unit CCE already knows. Only the spelling changes:
# a wrong unit (kg for kg/m2) is not listed and still fails.
_UNIT_SPELLINGS = {
    "kg/m2": "kg/m2",
    "m2": "m2",
    "ml/min/1.73m2": "mL/min/{1.73_m2}",
    "ml/min/{1.73m2}": "mL/min/{1.73_m2}",
    "ml/min/{1.73_m2}": "mL/min/{1.73_m2}",
    "ml/min": "mL/min",
    "meq/l": "meq/L",
    "mmhg": "mm[Hg]",
    "msec": "ms",
}
_SCORE_WORDS = {"", "point", "points", "score", "none", "unitless"}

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


def _normalize_unit(unit: Any, expected: str) -> Any:
    """Return the UCUM code for a unit CCE knows under another spelling."""
    if unit is None:
        return "1" if expected == "1" else unit
    if not isinstance(unit, str) or known_unit(unit):
        return unit
    key = "".join(unit.split()).lower()
    key = key.replace("\u00b2", "2").replace("**2", "2").replace("^2", "2")
    if expected == "1" and key in _SCORE_WORDS:
        return "1"
    return _UNIT_SPELLINGS.get(key, unit)


def normalize_outputs(rule_id: str, outputs: list) -> tuple[list, bool]:
    """Rewrite unit spellings in model outputs. Returns (outputs, changed)."""
    rule = get_rule(rule_id)
    if rule is None:
        return outputs, False
    expected = {spec.name: spec.unit for spec in rule.outputs}
    out, changed = [], False
    for item in outputs:
        name = item.get("name") if isinstance(item, dict) else None
        if isinstance(name, str) and name in expected:
            unit = _normalize_unit(item.get("unit"), expected[name])
            if unit != item.get("unit"):
                item, changed = {**item, "unit": unit}, True
        out.append(item)
    return out, changed


def _only_extra_decimals(record: dict) -> bool:
    """True when the answer is right and only carries more decimals than the rule reports.

    The answer must equal the unrounded result at its own number of decimals
    (compared at nine at most, so binary float noise doesn't count) and round
    to the expected value. 22.86 counts for an expected 22.9; 22.94 and 23 don't.
    """
    verdict = record["verdict"]
    if not set(verdict["reason_codes"]) <= {"precision_mismatch", "value_mismatch"}:
        return False
    case = record["case"]
    reference = evaluate_rule(case["rule_id"], case["inputs"])
    assert reference.rule is not None
    given = {
        item["name"]: item
        for item in reversed(record["candidate"]["outputs"])
        if isinstance(item, dict) and isinstance(item.get("name"), str)
    }
    for spec in reference.rule.outputs:
        item = given[spec.name]
        value = convert(parse_decimal(str(item["value"])), item["unit"], spec.unit)
        if value == reference.rounded_outputs[spec.name]:
            continue
        places = min(max(0, -int(value.as_tuple().exponent)), 9)
        raw = reference.raw_outputs[spec.name]
        if places <= spec.places or round_decimal(value, places, spec.rounding) != round_decimal(
            raw, places, spec.rounding
        ):
            return False
        if round_decimal(value, spec.places, spec.rounding) != reference.rounded_outputs[spec.name]:
            return False
    return True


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
    "explanation": ..., "record": <full CCE record>, "format_issues": [...]}``.

    ``value`` says whether the calculation is right. ``status`` is the strict
    CCE verdict, which also requires the rule's own number of decimals. An
    answer that is right but has extra decimals gets ``value`` 1.0, ``status``
    ``fail`` and ``format_issues`` ``["extra_decimals"]``.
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
    extra_decimals = _only_extra_decimals(record)
    passed = verdict["status"] == "pass" or extra_decimals
    return {
        "value": 1.0 if passed else 0.0,
        "format_issues": ["extra_decimals"] if extra_decimals else [],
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
            "format_issues": [],
            "status": record["verdict"]["status"],
            "reason_codes": ["invalid_value"],
            "explanation": "model output was not parseable JSON",
            "record": record,
        }
    outputs = parsed.get("outputs") if isinstance(parsed.get("outputs"), list) else []
    outputs, respelled = normalize_outputs(rule_id, outputs)
    result = score_calculation(rule_id, inputs, outputs, case_id=case_id)
    if respelled:
        result["format_issues"].append("unit_spelling")
    return result


try:  # Optional dependency: keep the module importable without inspect-ai.
    from inspect_ai.scorer import Score, Scorer, Target, accuracy, scorer, stderr
    from inspect_ai.solver import TaskState

    _HAS_INSPECT = True
except Exception:  # pragma: no cover - exercised only when inspect-ai is absent
    _HAS_INSPECT = False


if _HAS_INSPECT:

    @scorer(metrics=[accuracy(), stderr()])
    def cce_scorer() -> Scorer:
        """Inspect AI scorer returning 1.0 for a correct calculation, else 0.0."""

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
                    "format_issues": result["format_issues"],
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
    lines.append("Report:")
    for output in rule_spec.get("outputs", []):
        places = output["places"]
        decimals = "a whole number" if places == 0 else f"{places} decimal place{'s' if places != 1 else ''}"
        lines.append(f"- {output['name']}, unit \"{output['unit']}\", rounded to {decimals}")
    lines.append('Reply with JSON only: {"outputs":[{"name":...,"value":...,"unit":...}]}')
    return "\n".join(lines)
