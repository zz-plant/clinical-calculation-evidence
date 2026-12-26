from cce.engine import build_record, decode_replay_token, evaluate_rule, replay_token, verify
from cce.rules import get_rule

SCHEMA = "cce/0.1"


def _case(rule_id, inputs, case_id="c1", **extra):
    case = {"schema_version": SCHEMA, "case_id": case_id, "rule_id": rule_id, "inputs": inputs}
    case.update(extra)
    return case


def _candidate(rule_id, outputs, candidate_id="cand1", **extra):
    cand = {"schema_version": SCHEMA, "candidate_id": candidate_id, "rule_id": rule_id, "outputs": outputs}
    cand.update(extra)
    return cand


BMI_INPUTS = [
    {"name": "weight_kg", "value": "70", "unit": "kg"},
    {"name": "height_cm", "value": "175", "unit": "cm"},
]


def test_pass_verdict_has_no_witness():
    verdict, witness = verify(
        _case("bmi", BMI_INPUTS), _candidate("bmi", [{"name": "bmi", "value": "22.9", "unit": "kg/m2"}])
    )
    assert verdict["status"] == "pass"
    assert verdict["reason_codes"] == ["value_match"]
    assert witness is None
    assert verdict["expected"] == [{"name": "bmi", "value": "22.9", "unit": "kg/m2"}]


def test_equivalent_decimal_spelling_passes():
    verdict, _ = verify(
        _case("bmi", BMI_INPUTS), _candidate("bmi", [{"name": "bmi", "value": "22.90", "unit": "kg/m2"}])
    )
    assert verdict["status"] == "pass"


def test_float_candidate_value_is_accepted():
    verdict, _ = verify(
        _case("bmi", BMI_INPUTS), _candidate("bmi", [{"name": "bmi", "value": 22.9, "unit": "kg/m2"}])
    )
    assert verdict["status"] == "pass"


def test_fail_verdict_has_replayable_witness():
    verdict, witness = verify(
        _case("bmi", BMI_INPUTS), _candidate("bmi", [{"name": "bmi", "value": "25.0", "unit": "kg/m2"}])
    )
    assert verdict["status"] == "fail"
    assert verdict["reason_codes"] == ["value_mismatch"]
    assert witness is not None
    assert witness["kind"] == "mismatch"
    assert witness["replay_token"].startswith("cce1_")

    replayed = replay_token(witness["replay_token"])
    assert replayed["verdict"]["status"] == "fail"
    assert replayed["verdict"]["reason_codes"] == ["value_mismatch"]
    assert replayed["witness"]["kind"] == "mismatch"
    # Replay is deterministic: same token, same verdict.
    replayed_again = replay_token(witness["replay_token"])
    assert replayed_again["verdict"] == replayed["verdict"]


def test_unit_conversion_in_candidate_passes():
    # 2 g == 2000 mg
    verdict, _ = verify(
        _case("vancomycin_loading_dose", [{"name": "weight_kg", "value": "80", "unit": "kg"}]),
        _candidate("vancomycin_loading_dose", [{"name": "dose", "value": "2", "unit": "g"}]),
    )
    assert verdict["status"] == "pass"


def test_precision_mismatch_reason():
    verdict, witness = verify(
        _case("bmi", BMI_INPUTS),
        _candidate("bmi", [{"name": "bmi", "value": "22.857142857142857", "unit": "kg/m2"}]),
    )
    assert verdict["status"] == "fail"
    assert verdict["reason_codes"] == ["precision_mismatch"]
    assert witness is not None


def test_candidate_missing_unit_and_wrong_dimension():
    v1, _ = verify(
        _case("bmi", BMI_INPUTS), _candidate("bmi", [{"name": "bmi", "value": "22.9"}])
    )
    assert v1["status"] == "fail" and v1["reason_codes"] == ["missing_unit"]

    v2, _ = verify(
        _case("bmi", BMI_INPUTS), _candidate("bmi", [{"name": "bmi", "value": "22.9", "unit": "kg"}])
    )
    assert v2["status"] == "fail" and v2["reason_codes"] == ["unit_mismatch"]

    v3, _ = verify(
        _case("bmi", BMI_INPUTS), _candidate("bmi", [{"name": "bmi", "value": "22.9", "unit": "stone"}])
    )
    assert v3["status"] == "fail" and v3["reason_codes"] == ["unknown_unit"]


def test_invalid_inputs_produce_invalid_verdict_and_witness():
    verdict, witness = verify(
        _case("bmi", [{"name": "weight_kg", "value": "600", "unit": "kg"}, {"name": "height_cm", "value": "175", "unit": "cm"}]),
        _candidate("bmi", []),
    )
    assert verdict["status"] == "invalid"
    assert verdict["reason_codes"] == ["out_of_domain"]
    assert witness is not None and witness["kind"] == "invalid_input"
    replayed = replay_token(witness["replay_token"])
    assert replayed["verdict"]["status"] == "invalid"


def test_unknown_rule_is_error():
    verdict, witness = verify(
        _case("does_not_exist", BMI_INPUTS), _candidate("does_not_exist", [])
    )
    assert verdict["status"] == "error"
    assert verdict["reason_codes"] == ["unknown_rule"]
    assert witness is None


def test_rule_version_pin_mismatch():
    verdict, _ = verify(
        _case("bmi", BMI_INPUTS, rule_version="0.0.1"),
        _candidate("bmi", [{"name": "bmi", "value": "22.9", "unit": "kg/m2"}]),
    )
    assert verdict["status"] == "invalid"
    assert verdict["reason_codes"] == ["rule_version_mismatch"]

    wrong_digest = "sha256:" + "0" * 64
    verdict2, _ = verify(
        _case("bmi", BMI_INPUTS, rule_digest=wrong_digest),
        _candidate("bmi", [{"name": "bmi", "value": "22.9", "unit": "kg/m2"}]),
    )
    assert verdict2["status"] == "invalid"
    assert verdict2["reason_codes"] == ["rule_version_mismatch"]


def test_record_provenance_digests_are_bound():
    record = build_record(
        _case("bmi", BMI_INPUTS),
        _candidate("bmi", [{"name": "bmi", "value": "25.0", "unit": "kg/m2"}]),
        recorded_at="2026-12-26T00:00:00Z",
    )
    prov = record["provenance"]
    rule = get_rule("bmi")
    assert prov["case_digest"] == record["verdict"]["case_digest"]
    assert prov["candidate_digest"] == record["verdict"]["candidate_digest"]
    assert prov["rule_digest"] == rule.digest()
    assert prov["toolchain_digest"] == record["verdict"]["checker"]["toolchain_digest"]
    assert prov["verdict_digest"].startswith("sha256:")
    assert prov["witness_digest"].startswith("sha256:")
    assert record["recorded_at"] == "2026-12-26T00:00:00Z"


def test_evaluate_rule_rounding_ties_half_even():
    # BMI 20.05 -> 20.0 and 20.15 -> 20.2
    r1 = evaluate_rule(
        "bmi",
        [{"name": "weight_kg", "value": "80.2", "unit": "kg"}, {"name": "height_cm", "value": "200", "unit": "cm"}],
    )
    r2 = evaluate_rule(
        "bmi",
        [{"name": "weight_kg", "value": "80.6", "unit": "kg"}, {"name": "height_cm", "value": "200", "unit": "cm"}],
    )
    assert r1.expected_outputs[0]["value"] == "20.0"
    assert r2.expected_outputs[0]["value"] == "20.2"


def test_decode_replay_token_rejects_garbage():
    import pytest

    with pytest.raises(ValueError):
        decode_replay_token("not-a-token")
    with pytest.raises(ValueError):
        decode_replay_token("cce1_!!!")
