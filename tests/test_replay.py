from cce.engine import build_record, decode_replay_token, replay_token

SCHEMA = "cce/0.1"
BMI_INPUTS = [
    {"name": "weight_kg", "value": "70", "unit": "kg"},
    {"name": "height_cm", "value": "175", "unit": "cm"},
]


def _record(candidate_value="25.0"):
    case = {"schema_version": SCHEMA, "case_id": "c1", "rule_id": "bmi", "inputs": BMI_INPUTS, "seed": 42}
    cand = {
        "schema_version": SCHEMA,
        "candidate_id": "cand1",
        "rule_id": "bmi",
        "outputs": [{"name": "bmi", "value": candidate_value, "unit": "kg/m2"}],
    }
    return build_record(case, cand)


def test_token_is_self_contained_and_deterministic():
    r = _record()
    token = r["witness"]["replay_token"]
    payload = decode_replay_token(token)
    assert payload["r"] == "bmi"
    assert payload["s"] == 42
    assert payload["k"] == "mismatch"
    assert payload["i"] == [
        {"name": "height_cm", "value": "175", "unit": "cm"},
        {"name": "weight_kg", "value": "70", "unit": "kg"},
    ]
    # Re-encoding the same payload yields the same token.
    from cce.engine import _encode_token

    assert _encode_token(payload) == token


def test_replay_reproduces_failing_verdict():
    record = _record()
    token = record["witness"]["replay_token"]
    replayed = replay_token(token)
    assert replayed["verdict"]["status"] == "fail"
    assert replayed["verdict"]["reason_codes"] == ["value_mismatch"]
    assert replayed["provenance"]["rule_digest"] == record["provenance"]["rule_digest"]
    assert replayed["witness"]["kind"] == "mismatch"


def test_replay_of_invalid_input():
    case = {
        "schema_version": SCHEMA,
        "case_id": "bad",
        "rule_id": "bmi",
        "inputs": [
            {"name": "weight_kg", "value": "600", "unit": "kg"},
            {"name": "height_cm", "value": "175", "unit": "cm"},
        ],
    }
    cand = {"schema_version": SCHEMA, "candidate_id": "c", "rule_id": "bmi", "outputs": []}
    record = build_record(case, cand)
    replayed = replay_token(record["witness"]["replay_token"])
    assert replayed["verdict"]["status"] == "invalid"
    assert replayed["verdict"]["reason_codes"] == ["out_of_domain"]


def test_tampered_token_is_rejected():
    record = _record()
    token = record["witness"]["replay_token"]
    tampered = token[:-4] + "AAAA"
    result = replay_token(tampered)
    assert result["status"] == "error"


def test_rule_digest_mismatch_in_token():
    from cce.canonical import canonical_json
    from cce.engine import _encode_token
    from cce.identity import SCHEMA_VERSION

    payload = {
        "v": SCHEMA_VERSION,
        "r": "bmi",
        "d": "sha256:" + "1" * 64,
        "i": BMI_INPUTS,
        "s": 0,
        "k": "invalid_input",
        "rc": ["out_of_domain"],
    }
    token = _encode_token(payload)
    result = replay_token(token)
    assert result["status"] == "error"
    assert result["reason_codes"] == ["rule_version_mismatch"]
