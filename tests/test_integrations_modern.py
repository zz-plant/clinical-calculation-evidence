"""Tests for CCE modern integrations: Streamable HTTP MCP, SARIF 2.1.0, OTel, and LLM tool adapters."""

from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request

from cce.cli import main
from cce.engine import build_record
from cce.integrations import (
    anthropic_tools,
    dispatch_tool_call,
    openai_tools,
    record_to_sarif,
    to_otel_attributes,
)
from cce.mcp import PROTOCOL_VERSION, create_http_server


def _failing_record() -> dict:
    return build_record(
        {
            "rule_id": "pediatric_mg_kg_dose",
            "inputs": [
                {"name": "weight_kg", "value": "44", "unit": "[lb_av]"},
                {"name": "dose_per_kg", "value": "15", "unit": "mg/kg"},
                {"name": "max_single_dose", "value": "1000", "unit": "mg"},
            ],
        },
        {"outputs": [{"name": "dose", "value": "660", "unit": "mg"}]},
    )


def test_sarif_export_and_cli(tmp_path, capsys):
    rec = _failing_record()
    sarif = record_to_sarif(rec)
    assert sarif["version"] == "2.1.0"
    assert sarif["runs"][0]["tool"]["driver"]["name"] == "clinical-calculation-evidence"
    assert len(sarif["runs"][0]["results"]) == 1
    result = sarif["runs"][0]["results"][0]
    assert result["ruleId"] == "pediatric_mg_kg_dose"
    assert result["properties"]["replayToken"].startswith("cce1_")

    rec_path = tmp_path / "record.json"
    out_path = tmp_path / "out.sarif"
    rec_path.write_text(json.dumps(rec), encoding="utf-8")
    assert main(["sarif", "--record", str(rec_path), "--out", str(out_path)]) == 0
    written = json.loads(out_path.read_text(encoding="utf-8"))
    assert written["version"] == "2.1.0"
    assert len(written["runs"][0]["results"]) == 1


def test_otel_attributes_and_llm_tool_adapters():
    rec = _failing_record()
    attrs = to_otel_attributes(rec)
    assert attrs["gen_ai.operation.name"] == "evaluate_clinical_calculation"
    assert attrs["cce.rule.id"] == "pediatric_mg_kg_dose"
    assert attrs["cce.verdict.passed"] is False
    assert attrs["cce.witness.replay_token"].startswith("cce1_")

    oa = openai_tools()
    an = anthropic_tools()
    assert len(oa) == 7
    assert len(an) == 7
    assert oa[0]["type"] == "function"
    assert "input_schema" in an[0]

    out = dispatch_tool_call(
        "cce_evaluate",
        json.dumps(
            {
                "rule_id": "pediatric_mg_kg_dose",
                "inputs": [
                    {"name": "weight_kg", "value": "44", "unit": "[lb_av]"},
                    {"name": "dose_per_kg", "value": "15", "unit": "mg/kg"},
                    {"name": "max_single_dose", "value": "1000", "unit": "mg"},
                ],
            }
        ),
    )
    assert out["status"] == "ok"
    assert out["expected"] == [{"name": "dose", "value": "299", "unit": "mg"}]


def test_streamable_http_mcp_roundtrip():
    server = create_http_server(host="127.0.0.1", port=0)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/healthz") as resp:
            assert resp.status == 200
            body = json.loads(resp.read().decode("utf-8"))
            assert body["status"] == "ok"
            assert body["protocolVersion"] == PROTOCOL_VERSION

        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/mcp",
            data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": "server/discover"}).encode("utf-8"),
            headers={"Content-Type": "application/json", "MCP-Protocol-Version": PROTOCOL_VERSION},
            method="POST",
        )
        with urllib.request.urlopen(req) as resp:
            assert resp.status == 200
            assert resp.headers.get("MCP-Protocol-Version") == PROTOCOL_VERSION
            body = json.loads(resp.read().decode("utf-8"))
            assert "2026-07-28" in body["result"]["supportedVersions"]

        bad_req = urllib.request.Request(
            f"http://127.0.0.1:{port}/mcp",
            data=json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}).encode("utf-8"),
            headers={"Content-Type": "application/json", "MCP-Protocol-Version": "1999-01-01"},
            method="POST",
        )
        try:
            urllib.request.urlopen(bad_req)
            assert False, "expected HTTP 400"
        except urllib.error.HTTPError as err:
            assert err.code == 400
            payload = json.loads(err.read().decode("utf-8"))
            assert payload["error"]["code"] == -32022
            assert payload["error"]["data"]["requested"] == "1999-01-01"
            assert PROTOCOL_VERSION in payload["error"]["data"]["supported"]
    finally:
        server.shutdown()
        server.server_close()
