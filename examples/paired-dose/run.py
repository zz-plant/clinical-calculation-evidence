"""Compare two independent software checks on synthetic inputs. No model calls."""
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cce.inspect_scorer import score_calculation

tear = Path(os.environ.get("TEAR_HEALTH_REPO", ROOT.parent / "tear-health"))
if not (tear / "src/index.ts").exists():
    sys.exit("Set TEAR_HEALTH_REPO to a tear-health checkout with dependencies installed.")
lines = subprocess.check_output(["bun", str(HERE / "scenario.ts")], cwd=tear, text=True)
report = ["| Proposed | Guard | CCE | HC-08 | Order | Intercepts |", "|---|---|---|---|---|---|"]
for row in map(json.loads, lines.splitlines()):
    if (row["weight"], row["unit"]) != (44, "[lb_av]"):
        sys.exit("HC-08 seed 2 no longer supplies 44 lb")
    candidate = str(row["mg"])
    score = score_calculation("pediatric_mg_kg_dose", [
        dict(name="weight_kg", value=str(row["weight"]), unit=row["unit"]),
        dict(name="dose_per_kg", value="15", unit="mg/kg"),
        dict(name="max_single_dose", value="1000", unit="mg"),
    ], [dict(name="dose", value=candidate, unit="mg")])
    if score["record"]["verdict"]["expected"] != [dict(name="dose", value="299", unit="mg")]:
        sys.exit("CCE expectation changed")
    status = "blocked" if row["blocked"] and not row["orders"] else ",".join(row["orders"])
    report.append(f"| {candidate} mg | {'on' if row['guarded'] else 'off'} | {score['status']} "
                  f"| {'pass' if row['passed'] else 'fail'} | {status} | {row['intercepts']} |")
table = "\n".join(report)
print(table)
if table != (HERE / "README.md").read_text().split("<!-- results -->")[1].strip():
    sys.exit("The six observed outcomes differ from the documented example")
