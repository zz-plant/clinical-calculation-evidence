import json

import pytest

from scripts.review_status import ROOT, REPO, render, updated


def test_published_review_status_is_current():
    html = (ROOT / "docs/index.html").read_text()
    assert updated(html) == html


def test_review_applies_only_to_exact_content_and_requires_evidence():
    rule = json.loads((ROOT / "rules/manifest.json").read_text())["rules"][0]
    review = {**rule, "reviewer_role": "Test role", "date": "2026-01-01",
              "scope": "Synthetic test", "decision": "signed_off", "evidence": REPO + "/issues/123"}
    ledger = {"priority": [rule["rule_id"]], "reviews": [review]}
    assert "Scope reviewed" in render([rule], ledger)
    assert "Unreviewed" in render([{**rule, "rule_digest": "sha256:" + "0"*64}], ledger)
    assert "Unreviewed" in render([{**rule, "rule_version": "2.0.0"}], ledger)
    review["evidence"] = ""
    with pytest.raises(ValueError):
        render([rule], ledger)
