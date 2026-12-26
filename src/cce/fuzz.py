"""Seeded property testing with deterministic shrinking for the rule core.

The generator is a SplitMix64 tape: the same seed always produces the same
input sequence, independent of platform or Python hash randomization. When an
invariant fails, the input is shrunk deterministically and a replay token is
emitted so the failure can be reproduced offline.
"""

from __future__ import annotations

from decimal import Decimal, ROUND_DOWN, ROUND_FLOOR

from .canonical import digest_obj
from .engine import (
    SCHEMA_VERSION,
    _canonical_inputs,
    _encode_token,
    parse_inputs,
)
from .rules import Invariant, Rule, get_rule

MASK = (1 << 64) - 1


class Tape:
    """Deterministic SplitMix64 stream."""

    def __init__(self, seed: int):
        self.state = (int(seed) + 0x9E3779B97F4A7C15) & MASK
        self.draws = 0

    def next_u64(self) -> int:
        self.state = (self.state + 0x9E3779B97F4A7C15) & MASK
        z = self.state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK
        self.draws += 1
        return (z ^ (z >> 31)) & MASK

    def below(self, n: int) -> int:
        if n <= 0:
            raise ValueError("below(n) requires n > 0")
        return self.next_u64() % n


def _decimal_places(quantum: Decimal) -> int:
    exponent = quantum.as_tuple().exponent
    return max(0, -exponent) if isinstance(exponent, int) else 0


def _format_decimal(value: Decimal, places: int) -> str:
    return format(value, f".{places}f")


def _draw_inputs(rule: Rule, tape: Tape) -> list[dict]:
    inputs: list[dict] = []
    for spec in rule.inputs:
        if spec.kind == "decimal":
            assert spec.minimum is not None and spec.maximum is not None and spec.quantum is not None
            places = _decimal_places(spec.quantum)
            steps = int((spec.maximum - spec.minimum) / spec.quantum)
            roll = tape.below(16)
            if roll == 0:
                value = spec.minimum
            elif roll == 1:
                value = spec.maximum
            else:
                value = spec.minimum + spec.quantum * Decimal(tape.below(steps + 1))
            inputs.append({"name": spec.name, "value": _format_decimal(value, places), "unit": spec.unit})
        elif spec.kind == "bool":
            inputs.append({"name": spec.name, "value": bool(tape.below(2))})
        elif spec.kind == "enum":
            inputs.append({"name": spec.name, "value": spec.choices[tape.below(len(spec.choices))]})
    return inputs


def _values_and_outputs(rule: Rule, raw_inputs: list[dict]):
    values, errors = parse_inputs(rule, raw_inputs)
    if errors:
        return None, None
    outputs = rule.compute(values).outputs
    return values, outputs


def _invariant_holds(rule: Rule, invariant: Invariant, raw_inputs: list[dict]) -> bool:
    values, outputs = _values_and_outputs(rule, raw_inputs)
    if values is None or outputs is None:
        return True
    try:
        return bool(invariant.check(values, outputs, lambda vals: rule.compute(vals).outputs))
    except Exception:
        return False


def _simpler_decimals(spec, current: Decimal) -> list[Decimal]:
    """Deterministic candidate simplifications for a decimal input."""
    assert spec.minimum is not None and spec.maximum is not None and spec.quantum is not None
    lo, hi, q = spec.minimum, spec.maximum, spec.quantum
    candidates: list[Decimal] = [lo]
    # Integer version (truncated toward zero), then progressively fewer places.
    integer = current.to_integral_value(rounding=ROUND_FLOOR)
    candidates.append(integer)
    exponent = current.as_tuple().exponent
    if isinstance(exponent, int) and exponent < 0:
        for places in range(0, -exponent):
            step = Decimal(1).scaleb(-places)
            candidates.append(current.quantize(step, rounding=ROUND_DOWN))
    # Powers of ten below the current value.
    if current > 0:
        magnitude = current.adjusted()
        for power in range(magnitude, -1, -1):
            candidates.append(Decimal(10) ** power)
    # Halve the distance to the domain minimum, quantized down to the quantum.
    distance = current - lo
    for _ in range(6):
        distance = distance / 2
        if distance <= 0:
            break
        half = lo + (distance // q) * q
        candidates.append(half)
    out: list[Decimal] = []
    seen: set[Decimal] = set()
    for c in candidates:
        if c == current or c in seen:
            continue
        if c < lo or c > hi:
            continue
        # Keep candidates on the declared quantum grid.
        aligned = lo + ((c - lo) // q) * q
        if aligned < lo or aligned > hi or aligned in seen or aligned == current:
            continue
        seen.add(aligned)
        out.append(aligned)
    return out


def _shrink(rule: Rule, invariant: Invariant, raw_inputs: list[dict], max_evals: int = 400) -> tuple[list[dict], int, int]:
    """Greedy deterministic shrinking. Returns (shrunk_inputs, accepted_steps, evaluations)."""
    current = [dict(item) for item in raw_inputs]
    by_name = {spec.name: spec for spec in rule.inputs}
    accepted = 0
    evals = 0

    improved = True
    while improved and evals < max_evals:
        improved = False
        for index, item in enumerate(current):
            name = item.get("name")
            spec = by_name.get(name)
            if spec is None:
                continue
            if spec.kind == "decimal":
                current_value = Decimal(str(item["value"]))
                q = spec.quantum or Decimal(1)
                lo = spec.minimum if spec.minimum is not None else Decimal(0)
                places = _decimal_places(q)

                def fails_with(value: Decimal) -> bool:
                    nonlocal evals
                    if evals >= max_evals:
                        return False
                    trial = [dict(x) for x in current]
                    trial[index]["value"] = _format_decimal(value, places)
                    evals += 1
                    return not _invariant_holds(rule, invariant, trial)

                # Bisect toward the domain minimum on the declared quantum grid.
                if current_value > lo:
                    if fails_with(lo):
                        current[index]["value"] = _format_decimal(lo, places)
                        accepted += 1
                        improved = True
                        continue
                    good_idx = 0
                    bad_idx = int((current_value - lo) / q)
                    while bad_idx - good_idx > 1 and evals < max_evals:
                        mid_idx = good_idx + (bad_idx - good_idx) // 2
                        mid = lo + q * Decimal(mid_idx)
                        if fails_with(mid):
                            bad_idx = mid_idx
                        else:
                            good_idx = mid_idx
                    new_val = lo + q * Decimal(bad_idx)
                    if new_val < current_value:
                        current[index]["value"] = _format_decimal(new_val, places)
                        accepted += 1
                        improved = True
                        continue

                # Then try simpler representations (fewer decimals, powers of ten).
                for cand in _simpler_decimals(spec, current_value):
                    if evals >= max_evals:
                        break
                    if fails_with(cand):
                        current[index]["value"] = _format_decimal(cand, places)
                        accepted += 1
                        improved = True
                        break
            elif spec.kind == "bool":
                if item["value"] is True:
                    trial = [dict(x) for x in current]
                    trial[index]["value"] = False
                    evals += 1
                    if not _invariant_holds(rule, invariant, trial):
                        current = trial
                        accepted += 1
                        improved = True
            elif spec.kind == "enum":
                for choice in spec.choices:
                    if choice == item["value"]:
                        continue
                    trial = [dict(x) for x in current]
                    trial[index]["value"] = choice
                    evals += 1
                    if not _invariant_holds(rule, invariant, trial):
                        current = trial
                        accepted += 1
                        improved = True
                        break
    return current, accepted, evals


def _invariant_witness(
    rule: Rule,
    invariant: Invariant,
    original_inputs: list[dict],
    shrunk_inputs: list[dict],
    seed: int,
    trial: int,
    steps: int,
    evaluations: int,
) -> dict:
    inputs = _canonical_inputs(shrunk_inputs)
    payload = {
        "v": SCHEMA_VERSION,
        "r": rule.id,
        "d": rule.digest(),
        "i": inputs,
        "s": seed,
        "k": "invariant_violation",
        "p": invariant.id,
        "rc": ["invariant_violation"],
    }
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "invariant_violation",
        "rule_id": rule.id,
        "rule_digest": rule.digest(),
        "inputs": inputs,
        "invariant": invariant.id,
        "reason_codes": ["invariant_violation"],
        "seed": seed,
        "trial": trial,
        "replay_token": _encode_token(payload),
        "shrink": {
            "steps": steps,
            "evaluations": evaluations,
            "original_inputs_digest": digest_obj(_canonical_inputs(original_inputs)),
        },
    }


def fuzz_rule(rule_id: str, seed: int = 0, trials: int = 500) -> dict:
    """Run seeded property tests for one rule. Returns a result dict."""
    rule = get_rule(rule_id)
    if rule is None:
        return {
            "schema_version": SCHEMA_VERSION,
            "status": "error",
            "reason_codes": ["unknown_rule"],
            "rule_id": rule_id,
            "explanation": f"unknown rule: {rule_id}",
        }
    if trials < 0:
        return {
            "schema_version": SCHEMA_VERSION,
            "status": "error",
            "reason_codes": ["invalid_value"],
            "rule_id": rule_id,
            "explanation": "trials must be >= 0",
        }

    tape = Tape(seed)
    invariant_ids = [inv.id for inv in rule.invariants]
    for trial in range(trials):
        raw_inputs = _draw_inputs(rule, tape)
        for invariant in rule.invariants:
            if not _invariant_holds(rule, invariant, raw_inputs):
                shrunk, steps, evals = _shrink(rule, invariant, raw_inputs)
                witness = _invariant_witness(
                    rule, invariant, raw_inputs, shrunk, seed, trial, steps, evals
                )
                return {
                    "schema_version": SCHEMA_VERSION,
                    "status": "fail",
                    "reason_codes": ["invariant_violation"],
                    "rule_id": rule.id,
                    "rule_digest": rule.digest(),
                    "seed": seed,
                    "trials": trial + 1,
                    "invariants": invariant_ids,
                    "explanation": f"invariant {invariant.id} failed: {invariant.description}",
                    "witness": witness,
                }

    return {
        "schema_version": SCHEMA_VERSION,
        "status": "pass",
        "reason_codes": ["value_match"],
        "rule_id": rule.id,
        "rule_digest": rule.digest(),
        "seed": seed,
        "trials": trials,
        "invariants": invariant_ids,
        "explanation": f"{trials} seeded trials passed {len(invariant_ids)} invariants",
    }
