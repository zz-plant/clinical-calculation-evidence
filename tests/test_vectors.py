import json
from pathlib import Path

from cce.vectors import run_all_vectors

ROOT = Path(__file__).resolve().parent.parent


def test_all_vectors_pass():
    result = run_all_vectors(ROOT / "vectors")
    assert result["status"] == "pass", result
    assert result["suites"] == 12
    assert result["cases"] >= 100
    assert result["failures"] == 0


def test_every_rule_has_a_vector_suite():
    from cce.rules import list_rules

    files = {p.stem for p in (ROOT / "vectors").glob("*.json")}
    assert files == {r.id for r in list_rules()}


def test_vector_digests_match_current_rules():
    from cce.rules import get_rule

    for path in (ROOT / "vectors").glob("*.json"):
        suite = json.loads(path.read_text(encoding="utf-8"))
        rule = get_rule(suite["rule_id"])
        assert rule is not None
        assert suite["rule_version"] == rule.version
        assert suite["rule_digest"] == rule.digest()
