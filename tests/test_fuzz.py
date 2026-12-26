from decimal import Decimal

from cce.engine import replay_token
from cce.fuzz import _shrink, fuzz_rule
from cce.rules import (
    RULES,
    Citation,
    InputSpec,
    Invariant,
    OutputSpec,
    Rule,
    RuleResult,
    list_rules,
)


def test_all_rules_pass_seeded_properties():
    for rule in list_rules():
        for seed in (0, 1):
            result = fuzz_rule(rule.id, seed=seed, trials=80)
            assert result["status"] == "pass", (rule.id, seed, result)
            assert result["trials"] == 80
            assert result["invariants"]


def test_fuzz_is_deterministic():
    a = fuzz_rule("egfr_ckd_epi_2021", seed=7, trials=50)
    b = fuzz_rule("egfr_ckd_epi_2021", seed=7, trials=50)
    assert a == b


def test_fuzz_unknown_rule():
    result = fuzz_rule("nope", seed=0, trials=1)
    assert result["status"] == "error"
    assert result["reason_codes"] == ["unknown_rule"]


def _synthetic_rule() -> Rule:
    # Output x = 2 * weight; invariant x < 100 fails for weight >= 50.
    return Rule(
        id="synthetic_shrink",
        version="1.0.0",
        title="Synthetic shrink test",
        formula="x = 2 * weight_kg",
        citation=Citation(title="test", authors="test", source="test", year=2026),
        rounding_policy="test",
        inputs=(
            InputSpec(
                "weight_kg",
                "decimal",
                "weight",
                unit="kg",
                minimum=Decimal("0"),
                maximum=Decimal("100"),
                quantum=Decimal("1"),
            ),
        ),
        outputs=(OutputSpec("x", "1", 0, "half_even", "x"),),
        compute=lambda v: RuleResult(outputs={"x": v["weight_kg"] * Decimal("2")}, steps=[]),
        invariants=(
            Invariant(
                "x_lt_100",
                "x is less than 100",
                lambda v, o, ev: o["x"] < Decimal("100"),
            ),
        ),
    )


def test_shrinker_finds_minimal_boundary():
    rule = _synthetic_rule()
    inv = rule.invariants[0]
    original = [{"name": "weight_kg", "value": "97", "unit": "kg"}]
    shrunk, accepted, evals = _shrink(rule, inv, original)
    assert shrunk[0]["value"] == "50"
    assert accepted >= 1
    assert evals > 0


def test_invariant_violation_witness_is_shrunk_and_replayable(monkeypatch):
    rule = _synthetic_rule()
    monkeypatch.setitem(RULES, rule.id, rule)
    result = fuzz_rule(rule.id, seed=0, trials=200)
    assert result["status"] == "fail", result
    witness = result["witness"]
    assert witness["kind"] == "invariant_violation"
    assert witness["invariant"] == "x_lt_100"
    assert witness["inputs"] == [{"name": "weight_kg", "value": "50", "unit": "kg"}]
    assert witness["shrink"]["steps"] >= 1
    assert witness["shrink"]["original_inputs_digest"].startswith("sha256:")

    replayed = replay_token(witness["replay_token"])
    assert replayed["status"] == "fail"
    assert replayed["reason_codes"] == ["invariant_violation"]
    assert replayed["invariant"] == "x_lt_100"
