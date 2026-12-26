import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from cce.engine import build_record
from cce.rules import get_rule

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = ROOT / "schema" / "cce-v0.schema.json"
SCHEMA = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
VALIDATOR = Draft202012Validator(SCHEMA)


def _assert_valid(doc, label=""):
    errors = sorted(VALIDATOR.iter_errors(doc), key=lambda e: list(e.path))
    assert not errors, f"{label}: " + "; ".join(f"{list(e.path)}: {e.message}" for e in errors[:5])


def _case():
    return {
        "schema_version": "cce/0.1",
        "case_id": "bmi-1",
        "rule_id": "bmi",
        "inputs": [
            {"name": "weight_kg", "value": "70", "unit": "kg"},
            {"name": "height_cm", "value": "175", "unit": "cm"},
        ],
        "seed": 0,
    }


def _candidate(value="25.0"):
    return {
        "schema_version": "cce/0.1",
        "candidate_id": "cand-1",
        "rule_id": "bmi",
        "outputs": [{"name": "bmi", "value": value, "unit": "kg/m2"}],
    }


def test_schema_itself_is_valid():
    Draft202012Validator.check_schema(SCHEMA)


def test_schema_reason_codes_match_engine():
    from cce.engine import REASON_CODES

    schema_codes = set(SCHEMA["$defs"]["ReasonCode"]["enum"])
    assert schema_codes == set(REASON_CODES)


def test_case_and_candidate_validate():
    _assert_valid(_case(), "case")
    _assert_valid(_candidate(), "candidate")


def test_record_verdict_witness_validate_for_all_statuses():
    pass_record = build_record(_case(), _candidate("22.9"), recorded_at="2026-12-26T00:00:00Z")
    fail_record = build_record(_case(), _candidate("25.0"), recorded_at="2026-12-26T00:00:00Z")
    invalid_case = dict(_case(), inputs=[{"name": "weight_kg", "value": "600", "unit": "kg"}, {"name": "height_cm", "value": "175", "unit": "cm"}])
    invalid_record = build_record(invalid_case, _candidate("22.9"))

    _assert_valid(pass_record, "pass record")
    _assert_valid(fail_record, "fail record")
    _assert_valid(invalid_record, "invalid record")
    for rec in (pass_record, fail_record, invalid_record):
        _assert_valid(rec["verdict"], "verdict")
        _assert_valid(rec["case"], "embedded case")
        _assert_valid(rec["candidate"], "embedded candidate")
        if "witness" in rec:
            _assert_valid(rec["witness"], "witness")


def test_all_vector_files_validate_against_schema():
    for path in sorted((ROOT / "vectors").glob("*.json")):
        suite = json.loads(path.read_text(encoding="utf-8"))
        _assert_valid(suite, path.name)


def test_examples_validate():
    examples = sorted((ROOT / "examples").glob("*.json"))
    if not examples:
        pytest.skip("examples not generated yet")
    for path in examples:
        doc = json.loads(path.read_text(encoding="utf-8"))
        if path.name.endswith(".schema.json") or "fhir" in path.name or "prov" in path.name:
            continue
        _assert_valid(doc, path.name)


def test_bad_digest_is_rejected():
    doc = _case()
    doc["rule_digest"] = "sha256:abc"
    with pytest.raises(Exception):
        _assert_valid(doc, "bad digest")
