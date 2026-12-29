"""32-case Inspect AI task graded by CCE. Prompts include the formula.

Covers all 16 CCE reference rules (2 cases per rule: a standard clinical case
and a unit-conversion, rounding-tie, or cap-enforcement stress case).

Usage with Inspect AI:
    inspect eval integrations/inspect_ai/medcalc_slice.py --model <provider/model>

Offline self-test (zero API keys, zero network):
    python3 integrations/inspect_ai/medcalc_slice.py
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from cce.inspect_scorer import build_prompt, score_model_text
from cce.provenance import to_fhir_provenance
from cce.rules import get_rule, list_rules

VECTORS_DIR = Path(__file__).resolve().parent.parent.parent / "vectors"


def load_medcalc_slice() -> list[dict[str, Any]]:
    """Build a deterministic 32-case slice (2 computed cases per rule) from vectors/."""
    samples: list[dict[str, Any]] = []
    for rule in list_rules():
        suite_path = VECTORS_DIR / f"{rule.id}.json"
        suite = json.loads(suite_path.read_text(encoding="utf-8"))
        computed_cases = [c for c in suite["cases"] if c.get("expect", {}).get("status") == "computed"]
        for case in computed_cases[:2]:
            expected = case["expect"]["outputs"][0]
            samples.append(
                {
                    "id": case["case_id"],
                    "rule_id": rule.id,
                    "description": case["description"],
                    "prompt": build_prompt(rule.spec(), case["inputs"]),
                    "inputs": case["inputs"],
                    "target": f"{expected['value']} {expected['unit']}",
                    "expected_outputs": case["expect"]["outputs"],
                }
            )
    return samples


try:
    from inspect_ai import Task, task
    from inspect_ai.dataset import Sample
    from inspect_ai.solver import generate

    from cce.inspect_scorer import cce_scorer

    @task
    def medcalc_cce_slice() -> Task:
        """32-case MedCalc-style Inspect AI task covering all 16 CCE rules."""
        dataset = [
            Sample(
                id=item["id"],
                input=item["prompt"],
                target=item["target"],
                metadata={
                    "rule_id": item["rule_id"],
                    "inputs": item["inputs"],
                    "description": item["description"],
                },
            )
            for item in load_medcalc_slice()
        ]
        return Task(dataset=dataset, solver=[generate()], scorer=cce_scorer())

except Exception:  # pragma: no cover - inspect-ai optional
    pass


def main() -> int:
    """Offline sanity check: grade exact answers and one deliberate unit-swap error."""
    samples = load_medcalc_slice()
    passed = 0
    for item in samples:
        exact_json = json.dumps({"outputs": item["expected_outputs"]})
        res = score_model_text(item["rule_id"], item["inputs"], exact_json, case_id=item["id"])
        assert res["value"] == 1.0, (item["id"], res)
        passed += 1

    # Demonstrate catching a classic pediatric lb-vs-kg 2.2x overdose with a replay token.
    peds_rule = get_rule("pediatric_mg_kg_dose")
    assert peds_rule is not None
    bad = score_model_text(
        "pediatric_mg_kg_dose",
        [
            {"name": "weight_kg", "value": "44", "unit": "[lb_av]"},
            {"name": "dose_per_kg", "value": "15", "unit": "mg/kg"},
            {"name": "max_single_dose", "value": "1000", "unit": "mg"},
        ],
        json.dumps({"outputs": [{"name": "dose", "value": "660", "unit": "mg"}]}),
        case_id="peds-44lb-overdose-demo",
    )
    assert bad["value"] == 0.0
    prov = to_fhir_provenance(bad["record"])
    print(f"medcalc_cce_slice: {passed}/{len(samples)} exact cases passed across {len(list_rules())} rules")
    print(f"overdose demo caught: status={bad['status']} reason={bad['reason_codes']} token={bad['record']['witness']['replay_token'][:28]}...")
    print(f"fhir provenance: resourceType={prov['resourceType']} agent_type={prov['agent'][0]['who']['type']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
