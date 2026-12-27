from cce.engine import build_record
from cce.provenance import to_fhir_provenance, to_w3c_prov

SCHEMA = "cce/0.1"


def _record(candidate_value="25.0"):
    case = {
        "schema_version": SCHEMA,
        "case_id": "bmi-1",
        "rule_id": "bmi",
        "inputs": [
            {"name": "weight_kg", "value": "70", "unit": "kg"},
            {"name": "height_cm", "value": "175", "unit": "cm"},
        ],
        "seed": 7,
    }
    cand = {
        "schema_version": SCHEMA,
        "candidate_id": "cand-1",
        "rule_id": "bmi",
        "outputs": [{"name": "bmi", "value": candidate_value, "unit": "kg/m2"}],
    }
    return build_record(case, cand, recorded_at="2026-12-26T00:00:00Z")


def test_fhir_provenance_shape_and_digest_binding():
    record = _record()
    prov = record["provenance"]
    fhir = to_fhir_provenance(record)

    assert fhir["resourceType"] == "Provenance"
    assert fhir["meta"]["tag"][0]["code"] == SCHEMA
    assert fhir["recorded"] == "2026-12-26T00:00:00Z"
    assert fhir["activity"]["coding"][0]["code"] == "VERIFY"
    assert fhir["target"][0]["identifier"]["value"] == prov["case_digest"]
    assert fhir["target"][1]["identifier"]["value"] == prov["candidate_digest"]

    entities = {(e["what"]["identifier"]["system"], e["what"]["identifier"]["value"]) for e in fhir["entity"]}
    assert ("urn:cce:case", prov["case_digest"]) in entities
    assert ("urn:cce:candidate", prov["candidate_digest"]) in entities
    assert ("urn:cce:rule", prov["rule_digest"]) in entities
    assert ("urn:cce:verdict", prov["verdict_digest"]) in entities
    assert ("urn:cce:witness", prov["witness_digest"]) in entities

    assert fhir["agent"][0]["who"]["identifier"]["value"] == prov["toolchain_digest"]
    assert fhir["agent"][0]["who"]["type"] == "Device"
    agent_codings = {
        (c["system"], c["code"]) for c in fhir["agent"][0]["type"]["coding"]
    }
    assert (
        "http://terminology.hl7.org/CodeSystem/provenance-participant-type",
        "verifier",
    ) in agent_codings
    assert ("urn:cce:agent", "checker") in agent_codings
    allowed_roles = {"derivation", "revision", "quotation", "source", "removal"}
    assert all(e["role"] in allowed_roles for e in fhir["entity"])
    reason_codes = {r["coding"][0]["code"] for r in fhir["reason"]}
    assert reason_codes == {"value_mismatch"}


def test_fhir_provenance_pass_record_has_no_witness_entity():
    fhir = to_fhir_provenance(_record("22.9"))
    systems = {e["what"]["identifier"]["system"] for e in fhir["entity"]}
    assert "urn:cce:witness" not in systems
    assert fhir["reason"][0]["coding"][0]["code"] == "value_match"


def test_fhir_provenance_explicit_recorded_overrides():
    fhir = to_fhir_provenance(_record(), recorded="2030-01-01T00:00:00Z")
    assert fhir["recorded"] == "2030-01-01T00:00:00Z"


def test_w3c_prov_mapping():
    record = _record()
    prov = record["provenance"]
    w3c = to_w3c_prov(record)

    assert w3c["prefix"]["prov"] == "http://www.w3.org/ns/prov#"
    assert w3c["entity"]["cce:case"]["prov:value"] == prov["case_digest"]
    assert w3c["entity"]["cce:rule"]["prov:value"] == prov["rule_digest"]
    assert w3c["entity"]["cce:verdict"]["cce:status"] == "fail"
    assert w3c["entity"]["cce:witness"]["prov:value"] == prov["witness_digest"]
    assert w3c["activity"]["cce:verify"]["cce:seed"] == 7
    assert w3c["wasGeneratedBy"]["cce:verdict"]["prov:activity"] == "cce:verify"
    assert "cce:witness" in w3c["wasGeneratedBy"]
    assert len(w3c["used"]["cce:verify"]) == 4


def test_w3c_prov_pass_record_omits_witness():
    w3c = to_w3c_prov(_record("22.9"))
    assert "cce:witness" not in w3c["entity"]
    assert len(w3c["used"]["cce:verify"]) == 3
