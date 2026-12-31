"""Zero-dependency newline-delimited JSON-RPC stdio MCP server for CCE."""

from __future__ import annotations

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, TextIO

from .engine import build_record, evaluate_rule, replay_token
from .fhir_extract import extract_case_from_fhir_bundle
from .identity import SCHEMA_VERSION, TOOLCHAIN_DIGEST, VERSION
from .provenance import to_fhir_provenance, to_w3c_prov
from .rules import get_rule, list_rules

PROTOCOL_VERSION = "2026-07-28"
SUPPORTED_PROTOCOL_VERSIONS = (
    "2026-07-28",
    "2025-11-25",
    "2025-06-18",
    "2025-03-26",
    "2024-11-05",
)
_SUPPORTED_SET = frozenset(SUPPORTED_PROTOCOL_VERSIONS)
_META_PROTOCOL_KEY = "io.modelcontextprotocol/protocolVersion"
_READ_ONLY_ANNOTATIONS = {"readOnlyHint": True, "idempotentHint": True, "destructiveHint": False}

TOOLS: list[dict[str, Any]] = [
    {
        "name": "cce_list_rules",
        "description": "List all CCE reference calculation rules with version, title, and SHA-256 rule digest.",
        "annotations": _READ_ONLY_ANNOTATIONS,
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "cce_show_rule",
        "description": "Return the full specification, UCUM inputs/bounds, rounding policy, citation, and digest for one rule.",
        "annotations": _READ_ONLY_ANNOTATIONS,
        "inputSchema": {
            "type": "object",
            "properties": {"rule_id": {"type": "string"}},
            "required": ["rule_id"],
        },
    },
    {
        "name": "cce_evaluate",
        "description": "Evaluate a CCE calculation rule using exact decimal arithmetic and strict UCUM unit checking.",
        "annotations": _READ_ONLY_ANNOTATIONS,
        "inputSchema": {
            "type": "object",
            "properties": {
                "rule_id": {"type": "string"},
                "inputs": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string"},
                            "value": {},
                            "unit": {"type": "string"},
                        },
                        "required": ["name", "value"],
                    },
                },
            },
            "required": ["rule_id", "inputs"],
        },
    },
    {
        "name": "cce_verify",
        "description": "Verify a candidate answer against a CCE case and return the full evidence record with verdict, witness, cce1_ replay token, and provenance.",
        "annotations": _READ_ONLY_ANNOTATIONS,
        "inputSchema": {
            "type": "object",
            "properties": {
                "case": {"type": "object"},
                "candidate": {"type": "object"},
                "recorded_at": {"type": "string"},
            },
            "required": ["case", "candidate"],
        },
    },
    {
        "name": "cce_replay",
        "description": "Decode and re-execute a cce1_ replay token offline.",
        "annotations": _READ_ONLY_ANNOTATIONS,
        "inputSchema": {
            "type": "object",
            "properties": {"token": {"type": "string"}},
            "required": ["token"],
        },
    },
    {
        "name": "cce_provenance",
        "description": "Map a CCE evidence record to FHIR R4 Provenance or W3C PROV-JSON.",
        "annotations": _READ_ONLY_ANNOTATIONS,
        "inputSchema": {
            "type": "object",
            "properties": {
                "record": {"type": "object"},
                "format": {"type": "string", "enum": ["fhir", "prov"]},
                "recorded": {"type": "string"},
            },
            "required": ["record"],
        },
    },
    {
        "name": "cce_extract_fhir",
        "description": "Deterministically extract a CCE case from a synthetic FHIR R4 Bundle (Patient + final Observations) with source references and missing-input reporting.",
        "annotations": _READ_ONLY_ANNOTATIONS,
        "inputSchema": {
            "type": "object",
            "properties": {
                "bundle": {"type": "object"},
                "rule_id": {"type": "string"},
                "reference_date": {"type": "string"},
                "overrides": {"type": "array", "items": {"type": "object"}},
            },
            "required": ["bundle", "rule_id"],
        },
    },
]

_TOOL_NAMES = {tool["name"] for tool in TOOLS}


def call_tool(name: str, args: dict[str, Any]) -> dict[str, Any]:
    """Execute one CCE MCP tool and return its JSON-serializable payload."""
    if name == "cce_list_rules":
        return {
            "schema_version": SCHEMA_VERSION,
            "toolchain_digest": TOOLCHAIN_DIGEST,
            "rules": [
                {
                    "rule_id": r.id,
                    "rule_version": r.version,
                    "title": r.title,
                    "rule_digest": r.digest(),
                }
                for r in list_rules()
            ],
        }

    if name == "cce_show_rule":
        rule_id = args.get("rule_id")
        if not isinstance(rule_id, str) or not rule_id:
            return {"status": "invalid", "error": "rule_id is required"}
        rule = get_rule(rule_id)
        if rule is None:
            return {"status": "invalid", "error": f"unknown rule: {rule_id}"}
        return {"rule_digest": rule.digest(), **rule.spec()}

    if name == "cce_evaluate":
        rule_id = args.get("rule_id")
        raw_inputs = args.get("inputs")
        if not isinstance(rule_id, str) or not rule_id:
            return {"status": "invalid", "reason_codes": ["unknown_rule"], "messages": ["rule_id is required"]}
        res = evaluate_rule(rule_id, raw_inputs)
        if res.status != "ok" or res.rule is None:
            return {
                "status": res.status,
                "reason_codes": res.reason_codes,
                "messages": res.messages,
                **({"rule_version": res.rule.version, "rule_digest": res.rule.digest()} if res.rule else {}),
            }
        return {
            "status": "ok",
            "schema_version": SCHEMA_VERSION,
            "rule_id": res.rule.id,
            "rule_version": res.rule.version,
            "rule_digest": res.rule.digest(),
            "toolchain_digest": TOOLCHAIN_DIGEST,
            "expected": res.expected_outputs,
            "steps": res.steps,
        }

    if name == "cce_verify":
        case = args.get("case")
        candidate = args.get("candidate")
        recorded_at = args.get("recorded_at")
        return build_record(
            case,
            candidate,
            recorded_at=recorded_at if isinstance(recorded_at, str) else None,
        )

    if name == "cce_replay":
        token = args.get("token")
        if not isinstance(token, str) or not token:
            return {"status": "invalid", "error": "token is required"}
        return replay_token(token)

    if name == "cce_provenance":
        record = args.get("record")
        if not isinstance(record, dict):
            return {"status": "invalid", "error": "record must be an object"}
        fmt = args.get("format", "fhir")
        recorded = args.get("recorded")
        recorded_str = recorded if isinstance(recorded, str) else None
        if fmt == "prov":
            return to_w3c_prov(record, generated_at=recorded_str)
        return to_fhir_provenance(record, recorded=recorded_str)

    if name == "cce_extract_fhir":
        bundle = args.get("bundle")
        rule_id = args.get("rule_id")
        if not isinstance(bundle, dict) or not isinstance(rule_id, str):
            return {"status": "invalid", "error": "bundle (object) and rule_id (string) are required"}
        ref_date = args.get("reference_date")
        overrides = args.get("overrides")
        return extract_case_from_fhir_bundle(
            bundle,
            rule_id,
            reference_date=ref_date if isinstance(ref_date, str) else None,
            overrides=overrides if isinstance(overrides, list) else None,
        )

    raise KeyError(f"unknown tool: {name}")


def handle_request(request: dict[str, Any], *, http_version: str | None = None) -> dict[str, Any] | None:
    """Handle one JSON-RPC 2.0 MCP request object (dual-era 2026-07-28 + legacy)."""
    req_id = request.get("id")
    method = request.get("method", "")
    if not isinstance(method, str):
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32600, "message": "invalid request"}}
    if method.startswith("notifications/"):
        return None
    params_obj = request.get("params")
    declared = None
    if isinstance(params_obj, dict) and isinstance(params_obj.get("_meta"), dict):
        declared = params_obj["_meta"].get(_META_PROTOCOL_KEY)
        if declared is not None and (not isinstance(declared, str) or declared not in _SUPPORTED_SET):
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {
                    "code": -32022,
                    "message": f"unsupported protocol version: {declared}",
                    "data": {"supported": list(SUPPORTED_PROTOCOL_VERSIONS), "requested": declared},
                },
            }
    complete = {"resultType": "complete"} if (declared or http_version) == PROTOCOL_VERSION else {}
    if method == "server/discover":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "resultType": "complete",
                "supportedVersions": list(SUPPORTED_PROTOCOL_VERSIONS),
                "capabilities": {"tools": {}},
                "_meta": {"io.modelcontextprotocol/serverInfo": {"name": "cce-mcp", "version": VERSION}},
                "ttlMs": 3600000,
                "cacheScope": "public",
            },
        }
    if method == "initialize":
        requested = params_obj.get("protocolVersion") if isinstance(params_obj, dict) else None
        negotiated = requested if isinstance(requested, str) and requested in _SUPPORTED_SET else PROTOCOL_VERSION
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": negotiated,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "cce-mcp", "version": VERSION},
            },
        }
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": complete}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {**complete, "tools": TOOLS}}
    if method == "tools/call":
        params = request.get("params") or {}
        if not isinstance(params, dict):
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": "params must be an object"}}
        tool_name = params.get("name")
        raw_args = params.get("arguments")
        args = raw_args if isinstance(raw_args, dict) else {}
        if not isinstance(tool_name, str) or tool_name not in _TOOL_NAMES:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": f"unknown tool: {tool_name}"}}
        try:
            payload = call_tool(tool_name, args)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    **complete,
                    "content": [{"type": "text", "text": json.dumps(payload, sort_keys=True, ensure_ascii=False)}],
                    "structuredContent": payload,
                },
            }
        except Exception as exc:  # pragma: no cover - defensive
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32603, "message": str(exc)}}

    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"method not found: {method}"}}


def run_stdio_server(stdin: TextIO | None = None, stdout: TextIO | None = None) -> None:
    """Run the CCE MCP server over newline-delimited JSON-RPC on stdio."""
    inp = stdin or sys.stdin
    out = stdout or sys.stdout
    for line in inp:
        trimmed = line.strip()
        if not trimmed:
            continue
        try:
            req = json.loads(trimmed)
        except json.JSONDecodeError:
            resp: dict[str, Any] | None = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": "parse error"},
            }
        else:
            if not isinstance(req, dict):
                resp = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32600, "message": "invalid request"},
                }
            else:
                resp = handle_request(req)
        if resp is not None:
            out.write(json.dumps(resp, ensure_ascii=False) + "\n")
            out.flush()


def create_http_server(host: str = "127.0.0.1", port: int = 8765) -> ThreadingHTTPServer:
    """Create a zero-dependency Streamable HTTP MCP server (`POST /mcp` +
    `GET /healthz`) supporting `MCP-Protocol-Version` header negotiation.
    """

    class CceMcpHttpHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # pragma: no cover - quiet
            return

        def _send_json(self, status: int, body: dict[str, Any], proto: str = PROTOCOL_VERSION) -> None:
            raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("MCP-Protocol-Version", proto)
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:
            if self.path == "/healthz":
                self._send_json(
                    200,
                    {
                        "status": "ok",
                        "server": "cce-mcp",
                        "version": VERSION,
                        "protocolVersion": PROTOCOL_VERSION,
                        "supportedProtocolVersions": list(SUPPORTED_PROTOCOL_VERSIONS),
                    },
                )
                return
            self._send_json(404, {"error": "not found"})

        def do_POST(self) -> None:
            if self.path not in ("/mcp", "/"):
                self._send_json(404, {"error": "not found"})
                return
            header_ver = self.headers.get("MCP-Protocol-Version")
            if header_ver and header_ver not in _SUPPORTED_SET:
                self._send_json(
                    400,
                    {
                        "jsonrpc": "2.0",
                        "id": None,
                        "error": {
                            "code": -32022,
                            "message": f"unsupported protocol version: {header_ver}",
                            "data": {"supported": list(SUPPORTED_PROTOCOL_VERSIONS), "requested": header_ver},
                        },
                    },
                )
                return
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length)
            try:
                req = json.loads(raw.decode("utf-8"))
            except Exception:
                self._send_json(
                    400,
                    {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}},
                )
                return
            if not isinstance(req, dict):
                self._send_json(
                    400,
                    {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "invalid request"}},
                )
                return
            resp = handle_request(req, http_version=header_ver)
            proto = header_ver or PROTOCOL_VERSION
            if resp is None:
                self.send_response(202)
                self.send_header("MCP-Protocol-Version", proto)
                self.end_headers()
                return
            self._send_json(200, resp, proto=proto)

    return ThreadingHTTPServer((host, port), CceMcpHttpHandler)


def run_http_server(host: str = "127.0.0.1", port: int = 8765) -> None:
    """Run the CCE Streamable HTTP MCP server until interrupted."""
    server = create_http_server(host=host, port=port)
    bound_host, bound_port = server.server_address[:2]
    print(f"listening on http://{bound_host}:{bound_port}/mcp (Streamable HTTP MCP)", file=sys.stderr)
    try:
        server.serve_forever()
    except KeyboardInterrupt:  # pragma: no cover
        pass
    finally:
        server.server_close()
