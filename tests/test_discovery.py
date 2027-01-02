"""Tests for MCP registry and LLM/author discovery artifacts."""

from __future__ import annotations

import json
from pathlib import Path
import tomllib

ROOT = Path(__file__).resolve().parents[1]


def test_server_json_matches_pyproject_version():
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    version = pyproject["project"]["version"]
    server = json.loads((ROOT / "server.json").read_text(encoding="utf-8"))
    assert server["name"] == "io.github.zz-plant/clinical-calculation-evidence"
    assert server["version"] == version
    assert server["packages"][0]["identifier"] == "clinical-calculation-evidence"
    assert server["packages"][0]["version"] == version
    assert server["packages"][0]["transport"]["type"] == "stdio"


def test_llms_txt_and_authoring_rules_exist():
    llms = (ROOT / "docs" / "llms.txt").read_text(encoding="utf-8")
    authoring = (ROOT / "docs" / "authoring-rules.md").read_text(encoding="utf-8")
    assert "cce mcp" in llms
    assert "tear-health" in llms
    assert "cce mcp" in authoring
    assert "generate_vectors.py" in authoring
