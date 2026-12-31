"""Render review labels without changing any rule, vector or digest."""
import json
import re
from datetime import date
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = "https://github.com/zz-plant/clinical-calculation-evidence"
START = "<!-- review-status:start -->"
END = "<!-- review-status:end -->"
LABELS = {"changes_requested": "Changes requested", "signed_off": "Scope reviewed"}


def key(item):
    return item["rule_id"], item["rule_version"], item["rule_digest"]


def render(rules, ledger):
    current = {rule["rule_id"]: rule for rule in rules}
    priority = ledger["priority"]
    if len(priority) != len(set(priority)) or not set(priority) <= current.keys():
        raise ValueError("Unknown or duplicate priority rule")
    latest = {}
    for review in ledger["reviews"]:
        identity = key(review)
        when = date.fromisoformat(review["date"])
        if (not re.fullmatch(r"sha256:[0-9a-f]{64}", review["rule_digest"])
                or not review["scope"].strip() or not review["reviewer_role"].strip()
                or review["decision"] not in LABELS
                or when > date.today()
                or not re.fullmatch(re.escape(REPO) + r"/issues/[1-9]\d*(?:#issuecomment-\d+)?", review["evidence"])):
            raise ValueError("Invalid review record")
        if identity in latest and when < date.fromisoformat(latest[identity]["date"]):
            raise ValueError("Out-of-order decision")
        latest[identity] = review

    def row(rule):
        review = latest.get(key(rule))
        link = f'{REPO}/blob/main/vectors/{rule["rule_id"]}.json'
        status = '<span class="badge">Unreviewed</span>'
        if review:
            status = (f'<a class="badge" href="{escape(review["evidence"])}">'
                      f'{LABELS[review["decision"]]}</a>')
        return (f'      <li><a href="{link}">{escape(rule["title"])} '
                f'v{escape(rule["rule_version"])}</a>{status}</li>')

    others = [r for r in rules if r["rule_id"] not in priority]
    return "\n".join([
        '    <ul class="reviews">', *(row(current[i]) for i in priority), '    </ul>',
        f'    <details><summary>Other reference rules ({len(others)})</summary>',
        '    <ul class="reviews">', *(row(r) for r in others), '    </ul>', '    </details>',
    ])


def updated(html):
    rules = json.loads((ROOT / "rules/manifest.json").read_text())["rules"]
    ledger = json.loads((ROOT / "rules/reviews.json").read_text())
    before, rest = html.split(START)
    _, after = rest.split(END)
    return before + START + "\n" + render(rules, ledger) + "\n  " + END + after


if __name__ == "__main__":
    path = ROOT / "docs/index.html"
    path.write_text(updated(path.read_text()))
