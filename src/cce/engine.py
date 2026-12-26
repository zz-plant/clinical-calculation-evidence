"""Verification engine: evaluate cases, compare candidates, build verdicts and witnesses."""

from __future__ import annotations

import base64
import json
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

from .canonical import canonical_json, digest_obj
from .identity import SCHEMA_VERSION, TOOLCHAIN_DIGEST, VERSION
from .mathx import format_fixed, parse_decimal, round_decimal
from .rules import Invariant, Rule, get_rule
from .units import UnitError, convert, known_unit

REASON_CODES = (
    "value_match",
    "value_mismatch",
    "precision_mismatch",
    "unit_mismatch",
    "missing_unit",
    "unknown_unit",
    "missing_input",
    "unknown_input",
    "missing_output",
    "out_of_domain",
    "invalid_value",
    "unknown_rule",
    "rule_version_mismatch",
    "invariant_violation",
    "schema_invalid",
    "internal_error",
)

STATUSES = ("pass", "fail", "invalid", "error")
REPLAY_PREFIX = "cce1_"


@dataclass
class EvalResult:
    rule: Rule | None
    status: str  # "ok" | "invalid" | "error"
    values: dict = field(default_factory=dict)
    rounded_outputs: dict = field(default_factory=dict)  # name -> Decimal
    expected_outputs: list = field(default_factory=list)  # [{"name","value","unit"}]
    raw_outputs: dict = field(default_factory=dict)  # name -> Decimal
    steps: list = field(default_factory=list)
    reason_codes: list = field(default_factory=list)
    messages: list = field(default_factory=list)


def _dedupe_sorted(codes: list[str]) -> list[str]:
    return sorted(set(codes))


def _canonical_inputs(raw_inputs: list[dict]) -> list[dict]:
    """Inputs sorted by name for witnesses and replay tokens."""
    out = []
    for item in sorted(raw_inputs, key=lambda x: str(x.get("name", ""))):
        entry = {"name": item.get("name"), "value": item.get("value")}
        if "unit" in item and item["unit"] is not None:
            entry["unit"] = item["unit"]
        out.append(entry)
    return out


def parse_inputs(rule: Rule, raw_inputs: Any) -> tuple[dict, list[tuple[str, str]]]:
    """Validate and convert case inputs to canonical values.

    Returns (values, errors) where errors is a list of (reason_code, message).
    """
    errors: list[tuple[str, str]] = []
    if not isinstance(raw_inputs, list):
        return {}, [("schema_invalid", "inputs must be an array")]

    by_name: dict[str, dict] = {}
    for item in raw_inputs:
        if not isinstance(item, dict):
            errors.append(("schema_invalid", "each input must be an object"))
            continue
        name = item.get("name")
        if not isinstance(name, str):
            errors.append(("schema_invalid", "input name must be a string"))
            continue
        if name in by_name:
            errors.append(("invalid_value", f"duplicate input: {name}"))
            continue
        by_name[name] = item

    known_names = {spec.name for spec in rule.inputs}
    for name in sorted(by_name):
        if name not in known_names:
            errors.append(("unknown_input", f"unknown input: {name}"))

    values: dict = {}
    for spec in rule.inputs:
        item = by_name.get(spec.name)
        if item is None:
            errors.append(("missing_input", f"missing input: {spec.name}"))
            continue
        raw_value = item.get("value")
        unit = item.get("unit")

        if spec.kind == "decimal":
            try:
                value = parse_decimal(raw_value)
            except Exception as exc:
                errors.append(("invalid_value", f"input {spec.name}: {exc}"))
                continue
            if unit is None or unit == "":
                errors.append(("missing_unit", f"input {spec.name} requires UCUM unit {spec.unit!r}"))
                continue
            if not isinstance(unit, str):
                errors.append(("unit_mismatch", f"input {spec.name}: unit must be a string"))
                continue
            if not known_unit(unit):
                errors.append(("unknown_unit", f"input {spec.name}: unknown UCUM code {unit!r}"))
                continue
            try:
                value = convert(value, unit, spec.unit)
            except UnitError as exc:
                errors.append((exc.code, f"input {spec.name}: {exc.message}"))
                continue
            if spec.minimum is not None and value < spec.minimum:
                errors.append(("out_of_domain", f"input {spec.name}={value} is below minimum {spec.minimum}"))
                continue
            if spec.maximum is not None and value > spec.maximum:
                errors.append(("out_of_domain", f"input {spec.name}={value} is above maximum {spec.maximum}"))
                continue
            values[spec.name] = value

        elif spec.kind == "bool":
            if not isinstance(raw_value, bool):
                errors.append(("invalid_value", f"input {spec.name} must be a boolean"))
                continue
            if unit is not None:
                errors.append(("unit_mismatch", f"input {spec.name}: boolean input takes no unit"))
                continue
            values[spec.name] = raw_value

        elif spec.kind == "enum":
            if not isinstance(raw_value, str) or raw_value not in spec.choices:
                errors.append(
                    ("invalid_value", f"input {spec.name} must be one of {', '.join(spec.choices)}")
                )
                continue
            if unit is not None:
                errors.append(("unit_mismatch", f"input {spec.name}: enum input takes no unit"))
                continue
            values[spec.name] = raw_value

        else:
            errors.append(("internal_error", f"unsupported input kind {spec.kind!r}"))

    if not errors and rule.validate is not None:
        for code, message in rule.validate(values):
            errors.append((code, message))
    return values, errors


def evaluate_rule(rule_id: str, raw_inputs: Any) -> EvalResult:
    rule = get_rule(rule_id)
    if rule is None:
        return EvalResult(rule=None, status="error", reason_codes=["unknown_rule"], messages=[f"unknown rule: {rule_id}"])

    values, errors = parse_inputs(rule, raw_inputs)
    if errors:
        return EvalResult(
            rule=rule,
            status="invalid",
            reason_codes=_dedupe_sorted([code for code, _ in errors]),
            messages=[message for _, message in errors],
        )

    try:
        result = rule.compute(values)
    except Exception as exc:  # pragma: no cover - defensive
        return EvalResult(
            rule=rule,
            status="error",
            values=values,
            reason_codes=["internal_error"],
            messages=[f"rule computation failed: {exc}"],
        )

    rounded_outputs: dict[str, Decimal] = {}
    expected_outputs: list[dict] = []
    for spec in rule.outputs:
        raw = result.outputs[spec.name]
        rounded = round_decimal(raw, spec.places, spec.rounding)
        rounded_outputs[spec.name] = rounded
        expected_outputs.append(
            {"name": spec.name, "value": format_fixed(rounded, spec.places), "unit": spec.unit}
        )

    return EvalResult(
        rule=rule,
        status="ok",
        values=values,
        rounded_outputs=rounded_outputs,
        expected_outputs=expected_outputs,
        raw_outputs=dict(result.outputs),
        steps=result.steps,
    )


def _checker_block() -> dict:
    return {"name": "cce-reference", "version": VERSION, "toolchain_digest": TOOLCHAIN_DIGEST}


def _encode_token(payload: dict) -> str:
    raw = canonical_json(payload).encode("utf-8")
    token = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
    return REPLAY_PREFIX + token


def decode_replay_token(token: str) -> dict:
    if not isinstance(token, str) or not token.startswith(REPLAY_PREFIX):
        raise ValueError("not a cce1 replay token")
    body = token[len(REPLAY_PREFIX) :]
    padding = "=" * (-len(body) % 4)
    try:
        raw = base64.urlsafe_b64decode(body + padding)
        payload = json.loads(raw.decode("utf-8"))
    except Exception as exc:
        raise ValueError(f"malformed replay token: {exc}") from exc
    if not isinstance(payload, dict) or payload.get("v") != SCHEMA_VERSION:
        raise ValueError("unsupported replay token payload")
    return payload


def _candidate_outputs(candidate: Any) -> list[dict]:
    if isinstance(candidate, dict) and isinstance(candidate.get("outputs"), list):
        return [o for o in candidate["outputs"] if isinstance(o, dict)]
    return []


def _parse_candidate_decimal(value: Any) -> Decimal:
    """Candidates may be JSON strings, integers, or floats (LLM output)."""
    if isinstance(value, bool) or value is None:
        raise ValueError("candidate value must be numeric")
    if isinstance(value, float):
        d = Decimal(str(value))
    else:
        d = parse_decimal(value)
    if not d.is_finite():
        raise ValueError("non-finite candidate value")
    return d


def _scale_of(d: Decimal) -> int:
    exponent = d.as_tuple().exponent
    if not isinstance(exponent, int):
        return 0
    return max(0, -exponent)


def _compare_outputs(eval_result: EvalResult, candidate: Any) -> tuple[list[str], list[str]]:
    """Compare candidate outputs against expected. Returns (reason_codes, messages)."""
    rule = eval_result.rule
    assert rule is not None
    outputs = _candidate_outputs(candidate)
    by_name: dict[str, dict] = {}
    for item in outputs:
        name = item.get("name")
        if isinstance(name, str) and name not in by_name:
            by_name[name] = item

    codes: list[str] = []
    messages: list[str] = []

    for spec in rule.outputs:
        expected = eval_result.rounded_outputs[spec.name]
        raw = eval_result.raw_outputs[spec.name]
        item = by_name.get(spec.name)
        if item is None:
            codes.append("missing_output")
            messages.append(f"candidate is missing output {spec.name!r}")
            continue

        unit = item.get("unit")
        if unit is None or unit == "":
            codes.append("missing_unit")
            messages.append(f"candidate output {spec.name!r} is missing a unit (expected {spec.unit!r})")
            continue
        if not isinstance(unit, str) or not known_unit(unit):
            codes.append("unknown_unit")
            messages.append(f"candidate output {spec.name!r} has unknown UCUM unit {unit!r}")
            continue

        try:
            cand_value = _parse_candidate_decimal(item.get("value"))
        except Exception as exc:
            codes.append("invalid_value")
            messages.append(f"candidate output {spec.name!r}: {exc}")
            continue

        try:
            converted = convert(cand_value, unit, spec.unit)
        except UnitError as exc:
            codes.append(exc.code)
            messages.append(f"candidate output {spec.name!r}: {exc.message}")
            continue

        if converted == expected:
            continue

        # Did the candidate report the unrounded value instead of the declared precision?
        cand_places = _scale_of(cand_value)
        raw_at_candidate_scale = round_decimal(raw, cand_places, spec.rounding)
        cand_at_scale = round_decimal(converted, cand_places, spec.rounding)
        if cand_at_scale == raw_at_candidate_scale:
            codes.append("precision_mismatch")
            messages.append(
                f"candidate output {spec.name!r}={cand_value} matches the unrounded value at "
                f"{cand_places} places; expected {format_fixed(expected, spec.places)} at {spec.places} places"
            )
        else:
            codes.append("value_mismatch")
            messages.append(
                f"candidate output {spec.name!r}={cand_value} does not equal expected "
                f"{format_fixed(expected, spec.places)} {spec.unit}"
            )

    return _dedupe_sorted(codes), messages


def _invalid_witness(rule: Rule, raw_inputs: list[dict], seed: int, reason_codes: list[str]) -> dict:
    inputs = _canonical_inputs(raw_inputs) if isinstance(raw_inputs, list) else []
    payload = {
        "v": SCHEMA_VERSION,
        "r": rule.id,
        "d": rule.digest(),
        "i": inputs,
        "s": seed,
        "k": "invalid_input",
        "rc": reason_codes,
    }
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "invalid_input",
        "rule_id": rule.id,
        "rule_digest": rule.digest(),
        "inputs": inputs,
        "reason_codes": reason_codes,
        "seed": seed,
        "replay_token": _encode_token(payload),
        "shrink": {"steps": 0},
    }


def _mismatch_witness(
    rule: Rule,
    raw_inputs: list[dict],
    seed: int,
    expected: list[dict],
    candidate: Any,
    reason_codes: list[str],
) -> dict:
    inputs = _canonical_inputs(raw_inputs) if isinstance(raw_inputs, list) else []
    cand_outputs = _candidate_outputs(candidate)
    payload = {
        "v": SCHEMA_VERSION,
        "r": rule.id,
        "d": rule.digest(),
        "i": inputs,
        "s": seed,
        "k": "mismatch",
        "e": expected,
        "c": cand_outputs,
        "rc": reason_codes,
    }
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "mismatch",
        "rule_id": rule.id,
        "rule_digest": rule.digest(),
        "inputs": inputs,
        "expected": expected,
        "candidate": cand_outputs,
        "reason_codes": reason_codes,
        "seed": seed,
        "replay_token": _encode_token(payload),
        "shrink": {"steps": 0},
    }


def verify(case: dict, candidate: dict) -> tuple[dict, dict | None]:
    """Verify *candidate* against *case*. Returns (verdict, witness_or_none)."""
    if not isinstance(case, dict) or not isinstance(candidate, dict):
        verdict = {
            "schema_version": SCHEMA_VERSION,
            "status": "invalid",
            "reason_codes": ["schema_invalid"],
            "rule_id": None,
            "case_digest": digest_obj(case),
            "candidate_digest": digest_obj(candidate),
            "seed": 0,
            "explanation": "case and candidate must be JSON objects",
            "checker": _checker_block(),
        }
        return verdict, None

    rule_id = case.get("rule_id")
    seed = case.get("seed", 0)
    if not isinstance(seed, int) or isinstance(seed, bool):
        seed = 0
    case_digest = digest_obj(case)
    candidate_digest = digest_obj(candidate)

    def base(status: str, codes: list[str], explanation: str, **extra) -> dict:
        v = {
            "schema_version": SCHEMA_VERSION,
            "status": status,
            "reason_codes": codes,
            "rule_id": rule_id,
            "case_digest": case_digest,
            "candidate_digest": candidate_digest,
            "seed": seed,
            "explanation": explanation,
            "checker": _checker_block(),
        }
        v.update(extra)
        return v

    if not isinstance(rule_id, str):
        return base("invalid", ["schema_invalid"], "case.rule_id must be a string"), None

    rule = get_rule(rule_id)
    if rule is None:
        return base("error", ["unknown_rule"], f"unknown rule: {rule_id}"), None

    # Optional version pinning on case or candidate.
    pinned = case.get("rule_version") or candidate.get("rule_version")
    pinned_digest = case.get("rule_digest") or candidate.get("rule_digest")
    if pinned is not None and pinned != rule.version:
        return (
            base(
                "invalid",
                ["rule_version_mismatch"],
                f"pinned rule_version {pinned!r} does not match {rule.version!r}",
                rule_version=rule.version,
                rule_digest=rule.digest(),
            ),
            None,
        )
    if pinned_digest is not None and pinned_digest != rule.digest():
        return (
            base(
                "invalid",
                ["rule_version_mismatch"],
                "pinned rule_digest does not match the current rule specification",
                rule_version=rule.version,
                rule_digest=rule.digest(),
            ),
            None,
        )

    raw_inputs = case.get("inputs")
    eval_result = evaluate_rule(rule_id, raw_inputs)

    if eval_result.status == "error":
        return (
            base(
                "error",
                eval_result.reason_codes,
                "; ".join(eval_result.messages),
                rule_version=rule.version,
                rule_digest=rule.digest(),
            ),
            None,
        )

    if eval_result.status == "invalid":
        codes = eval_result.reason_codes
        verdict = base(
            "invalid",
            codes,
            "; ".join(eval_result.messages),
            rule_version=rule.version,
            rule_digest=rule.digest(),
        )
        witness = _invalid_witness(rule, raw_inputs if isinstance(raw_inputs, list) else [], seed, codes)
        return verdict, witness

    # Inputs valid: compare candidate.
    codes, messages = _compare_outputs(eval_result, candidate)
    if not codes:
        verdict = base(
            "pass",
            ["value_match"],
            "candidate output matches the reference rule at the declared precision and unit",
            rule_version=rule.version,
            rule_digest=rule.digest(),
            expected=eval_result.expected_outputs,
            candidate=_candidate_outputs(candidate),
            steps=eval_result.steps,
        )
        return verdict, None

    verdict = base(
        "fail",
        codes,
        "; ".join(messages),
        rule_version=rule.version,
        rule_digest=rule.digest(),
        expected=eval_result.expected_outputs,
        candidate=_candidate_outputs(candidate),
        steps=eval_result.steps,
    )
    witness = _mismatch_witness(
        rule,
        raw_inputs if isinstance(raw_inputs, list) else [],
        seed,
        eval_result.expected_outputs,
        candidate,
        codes,
    )
    return verdict, witness


def build_record(case: dict, candidate: dict, recorded_at: str | None = None) -> dict:
    """Build a complete evidence record with provenance digests."""
    verdict, witness = verify(case, candidate)
    rule = get_rule(case.get("rule_id")) if isinstance(case, dict) and isinstance(case.get("rule_id"), str) else None

    provenance: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "case_digest": digest_obj(case),
        "candidate_digest": digest_obj(candidate),
        "rule_id": rule.id if rule else None,
        "rule_version": rule.version if rule else None,
        "rule_digest": rule.digest() if rule else None,
        "toolchain_digest": TOOLCHAIN_DIGEST,
        "seed": verdict.get("seed", 0),
        "verdict_digest": digest_obj(verdict),
        "witness_digest": digest_obj(witness) if witness is not None else None,
        "standards": {
            "units": "UCUM (minimal subset; see spec/mappings.md)",
            "provenance": "W3C PROV and FHIR Provenance mappings (see spec/mappings.md)",
        },
    }

    record: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "case": case,
        "candidate": candidate,
        "verdict": verdict,
        "provenance": provenance,
    }
    if witness is not None:
        record["witness"] = witness
    if recorded_at is not None:
        record["recorded_at"] = recorded_at
    return record


def replay_token(token: str) -> dict:
    """Re-execute a replay token and return the reconstructed result."""
    try:
        payload = decode_replay_token(token)
    except ValueError as exc:
        return {"status": "error", "reason_codes": ["invalid_value"], "explanation": str(exc)}

    rule_id = payload.get("r")
    rule = get_rule(rule_id) if isinstance(rule_id, str) else None
    if rule is None:
        return {"status": "error", "reason_codes": ["unknown_rule"], "explanation": f"unknown rule: {rule_id}"}

    expected_digest = payload.get("d")
    if expected_digest is not None and expected_digest != rule.digest():
        return {
            "status": "error",
            "reason_codes": ["rule_version_mismatch"],
            "explanation": "replay token was produced for a different rule specification",
            "rule_id": rule.id,
            "rule_digest": rule.digest(),
        }

    kind = payload.get("k")
    inputs = payload.get("i", [])
    seed = payload.get("s", 0)

    if kind in ("mismatch", "invalid_input"):
        case = {
            "schema_version": SCHEMA_VERSION,
            "case_id": "replay",
            "rule_id": rule.id,
            "inputs": inputs,
            "seed": seed,
        }
        candidate = {
            "schema_version": SCHEMA_VERSION,
            "candidate_id": "replay",
            "rule_id": rule.id,
            "outputs": payload.get("c", []) if kind == "mismatch" else [],
        }
        return build_record(case, candidate)

    if kind == "invariant_violation":
        invariant_id = payload.get("p")
        values, errors = parse_inputs(rule, inputs)
        if errors:
            return {
                "status": "invalid",
                "reason_codes": _dedupe_sorted([code for code, _ in errors]),
                "explanation": "; ".join(msg for _, msg in errors),
                "rule_id": rule.id,
                "rule_digest": rule.digest(),
            }
        invariant = next((inv for inv in rule.invariants if inv.id == invariant_id), None)
        if invariant is None:
            return {
                "status": "error",
                "reason_codes": ["unknown_input"],
                "explanation": f"unknown invariant: {invariant_id}",
                "rule_id": rule.id,
                "rule_digest": rule.digest(),
            }
        outputs = rule.compute(values).outputs
        holds = invariant.check(values, outputs, lambda vals: rule.compute(vals).outputs)
        return {
            "status": "pass" if holds else "fail",
            "reason_codes": ["value_match"] if holds else ["invariant_violation"],
            "rule_id": rule.id,
            "rule_digest": rule.digest(),
            "inputs": inputs,
            "invariant": invariant.id,
            "explanation": invariant.description,
            "seed": seed,
        }

    return {"status": "error", "reason_codes": ["schema_invalid"], "explanation": f"unknown witness kind: {kind}"}
