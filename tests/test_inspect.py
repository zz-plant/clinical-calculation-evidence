import json

import cce_scorer

BMI_INPUTS = [
    {"name": "weight_kg", "value": "70", "unit": "kg"},
    {"name": "height_cm", "value": "175", "unit": "cm"},
]


def test_score_calculation_pass():
    result = cce_scorer.score_calculation(
        "bmi", BMI_INPUTS, [{"name": "bmi", "value": "22.9", "unit": "kg/m2"}]
    )
    assert result["value"] == 1.0
    assert result["status"] == "pass"
    assert result["reason_codes"] == ["value_match"]
    assert result["record"]["verdict"]["status"] == "pass"


def test_score_calculation_fail_includes_witness_and_provenance():
    result = cce_scorer.score_calculation(
        "bmi", BMI_INPUTS, [{"name": "bmi", "value": "25.0", "unit": "kg/m2"}]
    )
    assert result["value"] == 0.0
    assert result["status"] == "fail"
    record = result["record"]
    assert record["witness"]["kind"] == "mismatch"
    assert record["witness"]["replay_token"].startswith("cce1_")
    assert record["provenance"]["rule_digest"].startswith("sha256:")


def test_score_model_text_plain_and_fenced_json():
    text = json.dumps({"outputs": [{"name": "bmi", "value": "22.9", "unit": "kg/m2"}]})
    assert cce_scorer.score_model_text("bmi", BMI_INPUTS, text)["value"] == 1.0

    fenced = "Here is the answer:\n```json\n" + text + "\n```"
    assert cce_scorer.score_model_text("bmi", BMI_INPUTS, fenced)["value"] == 1.0


def test_score_model_text_unparseable_is_zero():
    result = cce_scorer.score_model_text("bmi", BMI_INPUTS, "The BMI is about 22.9.")
    assert result["value"] == 0.0
    assert result["status"] == "fail"
    assert result["reason_codes"] == ["invalid_value"]


def test_score_model_text_wrong_unit_is_zero():
    text = json.dumps({"outputs": [{"name": "bmi", "value": "22.9", "unit": "kg"}]})
    result = cce_scorer.score_model_text("bmi", BMI_INPUTS, text)
    assert result["value"] == 0.0
    assert result["reason_codes"] == ["unit_mismatch"]


def _bmi_text(value, unit="kg/m2"):
    return json.dumps({"outputs": [{"name": "bmi", "value": value, "unit": unit}]})


def test_right_answer_with_extra_decimals_scores_one_and_says_so():
    """70 kg at 175 cm is 22.857...; the rule reports 22.9."""
    for value in ("22.86", "22.857", 22.857142857142858):
        result = cce_scorer.score_model_text("bmi", BMI_INPUTS, _bmi_text(value))
        assert result["value"] == 1.0, value
        assert result["status"] == "fail", value  # the strict verdict is unchanged
        assert result["format_issues"] == ["extra_decimals"], value


def test_near_misses_still_score_zero():
    for value in ("22.94", "22.85", "22.8", "23", "22.9000001", "-22.86"):
        result = cce_scorer.score_model_text("bmi", BMI_INPUTS, _bmi_text(value))
        assert result["value"] == 0.0, value
        assert result["format_issues"] == [], value


def test_common_unit_spellings_are_read_and_wrong_units_are_not():
    for unit in ("kg/m^2", "kg/m\u00b2", "kg/m**2", "KG/M2"):
        result = cce_scorer.score_model_text("bmi", BMI_INPUTS, _bmi_text("22.9", unit))
        assert result["value"] == 1.0, unit
        assert result["format_issues"] == ["unit_spelling"], unit
    for unit, code in (("kg", "unit_mismatch"), ("lb/in2", "unknown_unit"), (None, "missing_unit")):
        result = cce_scorer.score_model_text("bmi", BMI_INPUTS, _bmi_text("22.9", unit))
        assert result["value"] == 0.0, unit
        assert result["reason_codes"] == [code], unit


def test_malformed_outputs_are_scored_not_raised():
    good = {"name": "bmi", "value": "22.86", "unit": "kg/m2"}
    for junk in (None, "bmi", 3, {"name": ["bmi"]}, {"name": {"a": 1}}, {}):
        text = json.dumps({"outputs": [good, junk]})
        assert cce_scorer.score_model_text("bmi", BMI_INPUTS, text)["value"] == 1.0, junk
        text = json.dumps({"outputs": [junk]})
        assert cce_scorer.score_model_text("bmi", BMI_INPUTS, text)["value"] == 0.0, junk


def test_scores_need_no_unit():
    inputs = [
        {"name": "age_years", "value": "76", "unit": "a"},
        {"name": "sex", "value": "female"},
        *(
            {"name": name, "value": False}
            for name in ("chf", "hypertension", "diabetes", "stroke_tia_thromboembolism", "vascular_disease")
        ),
    ]
    for item in ({"name": "score", "value": 3}, {"name": "score", "value": 3, "unit": "points"}):
        text = json.dumps({"outputs": [item]})
        assert cce_scorer.score_model_text("cha2ds2_vasc", inputs, text)["value"] == 1.0


def test_prompt_names_every_output_unit_and_its_decimals():
    from cce.rules import list_rules

    for rule in list_rules():
        prompt = cce_scorer.build_prompt(rule.spec(), [])
        for output in rule.outputs:
            assert f'- {output.name}, unit "{output.unit}", rounded to ' in prompt, rule.id


def test_inspect_scorer_with_real_inspect_ai():
    import asyncio
    from types import SimpleNamespace

    import pytest

    pytest.importorskip("inspect_ai")
    import cce_scorer as scorer_module

    if not getattr(scorer_module, "_HAS_INSPECT", False):
        pytest.skip("inspect_ai not available at import time")

    scorer = scorer_module.cce_scorer()
    state = SimpleNamespace(
        metadata={"rule_id": "bmi", "inputs": BMI_INPUTS},
        output=SimpleNamespace(
            completion=json.dumps({"outputs": [{"name": "bmi", "value": "22.9", "unit": "kg/m2"}]})
        ),
        sample_id="inspect-test",
    )
    result = asyncio.run(scorer(state, None))
    assert result.value == 1.0
    assert result.metadata["status"] == "pass"

    state.output.completion = json.dumps(
        {"outputs": [{"name": "bmi", "value": "25.0", "unit": "kg/m2"}]}
    )
    result2 = asyncio.run(scorer(state, None))
    assert result2.value == 0.0
    assert result2.metadata["status"] == "fail"
    assert result2.metadata["witness"]["replay_token"].startswith("cce1_")


def test_inspect_registry_module_and_packaged_scorer():
    import cce._registry as registry
    import cce.inspect_scorer as packaged

    assert packaged.score_calculation is cce_scorer.score_calculation
    if packaged._HAS_INSPECT:
        assert "cce_scorer" in registry.__all__
        assert registry.cce_scorer is packaged.cce_scorer
