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
