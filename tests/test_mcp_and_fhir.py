"""Tests for the CCE stdio MCP server and FHIR R4 Bundle extractor."""

from __future__ import annotations

import io
import json

from cce.cli import main
from cce.engine import build_record
from cce.fhir_extract import extract_case_from_fhir_bundle
from cce.mcp import call_tool, handle_request, run_stdio_server


def _synthetic_bundle() -> dict:
    return {
        "resourceType": "Bundle",
        "type": "collection",
        "entry": [
            {
                "resource": {
                    "resourceType": "Patient",
                    "id": "pat-syn-1",
                    "gender": "female",
                    "birthDate": "1960-05-10",
                }
            },
            {
                "resource": {
                    "resourceType": "Observation",
                    "id": "obs-wt-1",
                    "status": "final",
                    "effectiveDateTime": "2026-06-01T10:00:00Z",
                    "code": {"coding": [{"system": "http://loinc.org", "code": "29463-7"}]},
                    "valueQuantity": {"value": 44, "code": "[lb_av]"},
                }
            },
            {
                "resource": {
                    "resourceType": "Observation",
                    "id": "obs-cr-prelim",
                    "status": "preliminary",
                    "effectiveDateTime": "2026-06-02T10:00:00Z",
                    "code": {"coding": [{"system": "http://loinc.org", "code": "2160-0"}]},
                    "valueQuantity": {"value": 0.9, "code": "mg/dL"},
                }
            },
            {
                "resource": {
                    "resourceType": "Observation",
                    "id": "obs-cr-final",
                    "status": "final",
                    "effectiveDateTime": "2026-06-01T10:00:00Z",
                    "code": {"coding": [{"system": "http://loinc.org", "code": "2160-0"}]},
                    "valueQuantity": {"value": 1.2, "code": "mg/dL"},
                }
            },
        ],
    }


def test_mcp_initialize_list_and_evaluate():
    discover = handle_request({"jsonrpc": "2.0", "id": 0, "method": "server/discover"})
    assert discover is not None
    info = discover["result"]
    assert "2026-07-28" in info["supportedVersions"]
    assert info["resultType"] == "complete"
    assert info["cacheScope"] == "public" and info["ttlMs"] > 0
    assert info["_meta"]["io.modelcontextprotocol/serverInfo"]["name"] == "cce-mcp"

    init = handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
    assert init is not None
    assert init["result"]["serverInfo"]["name"] == "cce-mcp"
    assert init["result"]["protocolVersion"] == "2026-07-28"

    init_legacy = handle_request(
        {"jsonrpc": "2.0", "id": 11, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}}
    )
    assert init_legacy is not None
    assert init_legacy["result"]["protocolVersion"] == "2024-11-05"

    bad_ver = handle_request(
        {
            "jsonrpc": "2.0",
            "id": 12,
            "method": "tools/list",
            "params": {"_meta": {"io.modelcontextprotocol/protocolVersion": "1999-01-01"}},
        }
    )
    assert bad_ver is not None
    assert bad_ver["error"]["code"] == -32022
    assert bad_ver["error"]["data"] == {"supported": info["supportedVersions"], "requested": "1999-01-01"}

    listed = handle_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    assert listed is not None
    tool_names = [t["name"] for t in listed["result"]["tools"]]
    assert "cce_evaluate" in tool_names
    assert "cce_verify" in tool_names
    assert "cce_replay" in tool_names
    assert "cce_extract_fhir" in tool_names
    assert all(t["annotations"]["readOnlyHint"] is True for t in listed["result"]["tools"])

    eval_resp = handle_request(
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": "cce_evaluate",
                "arguments": {
                    "rule_id": "pediatric_mg_kg_dose",
                    "inputs": [
                        {"name": "weight_kg", "value": "44", "unit": "[lb_av]"},
                        {"name": "dose_per_kg", "value": "15", "unit": "mg/kg"},
                        {"name": "max_single_dose", "value": "1000", "unit": "mg"},
                    ],
                },
            },
        }
    )
    assert eval_resp is not None
    payload = json.loads(eval_resp["result"]["content"][0]["text"])
    assert payload["status"] == "ok"
    assert payload["expected"] == [{"name": "dose", "value": "299", "unit": "mg"}]
    assert eval_resp["result"]["structuredContent"] == payload


def test_mcp_verify_replay_and_provenance():
    case = {
        "rule_id": "pediatric_mg_kg_dose",
        "inputs": [
            {"name": "weight_kg", "value": "44", "unit": "[lb_av]"},
            {"name": "dose_per_kg", "value": "15", "unit": "mg/kg"},
            {"name": "max_single_dose", "value": "1000", "unit": "mg"},
        ],
    }
    candidate = {"outputs": [{"name": "dose", "value": "660", "unit": "mg"}]}
    record = call_tool("cce_verify", {"case": case, "candidate": candidate})
    assert record["verdict"]["status"] == "fail"
    token = record["witness"]["replay_token"]
    assert token.startswith("cce1_")

    replayed = call_tool("cce_replay", {"token": token})
    assert replayed["verdict"]["status"] == "fail"

    fhir_prov = call_tool("cce_provenance", {"record": record, "format": "fhir"})
    assert fhir_prov["resourceType"] == "Provenance"


def test_mcp_stdio_roundtrip():
    inp = io.StringIO(
        json.dumps({"jsonrpc": "2.0", "id": 1, "method": "ping"})
        + "\n"
        + json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"})
        + "\n"
        + json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "cce_list_rules", "arguments": {}}})
        + "\n"
    )
    out = io.StringIO()
    run_stdio_server(stdin=inp, stdout=out)
    lines = [json.loads(line) for line in out.getvalue().splitlines() if line.strip()]
    assert len(lines) == 2
    assert lines[0] == {"jsonrpc": "2.0", "id": 1, "result": {}}
    rules_payload = json.loads(lines[1]["result"]["content"][0]["text"])
    assert len(rules_payload["rules"]) == 16


def test_extract_case_from_fhir_bundle_skips_preliminary_and_preserves_ucum():
    bundle = _synthetic_bundle()
    extracted = extract_case_from_fhir_bundle(bundle, "cockcroft_gault")
    assert extracted["status"] == "ok"
    assert extracted["missing_inputs"] == []
    # Preliminary creatinine is skipped; final creatinine (1.2 mg/dL) is selected.
    assert len(extracted["skipped_observations"]) == 1
    assert extracted["skipped_observations"][0]["reason"] == "non_final_status"
    inputs_by_name = {i["name"]: i for i in extracted["case"]["inputs"]}
    assert inputs_by_name["weight_kg"] == {"name": "weight_kg", "value": "44", "unit": "[lb_av]"}
    assert inputs_by_name["serum_creatinine"] == {"name": "serum_creatinine", "value": "1.2", "unit": "mg/dL"}
    assert inputs_by_name["age_years"] == {"name": "age_years", "value": "66", "unit": "a"}
    assert inputs_by_name["sex"] == {"name": "sex", "value": "female"}

    # Extracted case feeds directly into CCE verification.
    record = build_record(extracted["case"], {"outputs": [{"name": "crcl", "value": "14.5", "unit": "mL/min"}]})
    assert record["verdict"]["status"] in ("pass", "fail")
    assert record["verdict"]["expected"][0]["unit"] == "mL/min"


def test_extract_fhir_cli(tmp_path, capsys):
    bundle_path = tmp_path / "bundle.json"
    out_path = tmp_path / "case.json"
    bundle_path.write_text(json.dumps(_synthetic_bundle()), encoding="utf-8")
    code = main(["extract-fhir", "--bundle", str(bundle_path), "--rule", "cockcroft_gault", "--out", str(out_path)])
    assert code == 0
    saved = json.loads(out_path.read_text(encoding="utf-8"))
    assert saved["rule_id"] == "cockcroft_gault"
    assert len(saved["inputs"]) == 4


def test_result_discriminator_depends_on_declared_version():
    for method in ("ping", "tools/list", "tools/call"):
        params = {"name": "cce_list_rules"} if method == "tools/call" else {}
        request = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
        assert "resultType" not in handle_request(request)["result"]
        assert handle_request(request, http_version="2026-07-28")["result"]["resultType"] == "complete"
        params["_meta"] = {"io.modelcontextprotocol/protocolVersion": "2026-07-28"}
        assert handle_request(request)["result"]["resultType"] == "complete"
        params["_meta"]["io.modelcontextprotocol/protocolVersion"] = "2025-11-25"
        assert "resultType" not in handle_request(request)["result"]


def test_extract_fhir_flags_conflicting_same_timestamp_units():
    bundle = {
        "resourceType": "Bundle",
        "type": "collection",
        "entry": [
            {
                "resource": {
                    "resourceType": "Observation",
                    "id": "obs-wt-lb",
                    "status": "final",
                    "effectiveDateTime": "2026-12-29T08:00:00Z",
                    "code": {"coding": [{"system": "http://loinc.org", "code": "29463-7"}]},
                    "valueQuantity": {"value": 44, "code": "[lb_av]"},
                }
            },
            {
                "resource": {
                    "resourceType": "Observation",
                    "id": "obs-wt-kg",
                    "status": "final",
                    "effectiveDateTime": "2026-12-29T08:00:00Z",
                    "code": {"coding": [{"system": "http://loinc.org", "code": "29463-7"}]},
                    "valueQuantity": {"value": 44, "code": "kg"},
                }
            },
        ],
    }
    extracted = extract_case_from_fhir_bundle(bundle, "pediatric_mg_kg_dose")
    assert extracted["status"] == "conflict"
    assert len(extracted["conflicting_observations"]) == 1
    assert extracted["conflicting_observations"][0]["input"] == "weight_kg"
