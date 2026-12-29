"""Example Inspect AI task using the CCE scorer.

From the repository root, install the Inspect extra and run the task::

    python -m pip install -e ".[inspect]"
    inspect eval integrations/inspect_ai/example_task.py --model <provider/model>

The scorer verifies model JSON output against the CCE rule core and records a
verdict, replayable witness on failure, and provenance digests in Score.metadata.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
sys.path.insert(0, str(_HERE.parent.parent / "src"))

from cce_scorer import build_prompt, cce_scorer  # noqa: E402
from cce.rules import get_rule  # noqa: E402

from inspect_ai import Task, task  # noqa: E402
from inspect_ai.dataset import Sample  # noqa: E402
from inspect_ai.solver import generate  # noqa: E402


def _sample(case_id: str, rule_id: str, inputs: list[dict], target: str) -> Sample:
    rule = get_rule(rule_id)
    assert rule is not None
    prompt = build_prompt(rule.spec(), inputs)
    return Sample(
        id=case_id,
        input=prompt,
        target=target,
        metadata={"rule_id": rule_id, "inputs": inputs},
    )


@task
def clinical_calc_evidence_demo() -> Task:
    samples = [
        _sample(
            "bmi-70-175",
            "bmi",
            [
                {"name": "weight_kg", "value": "70", "unit": "kg"},
                {"name": "height_cm", "value": "175", "unit": "cm"},
            ],
            "22.9 kg/m2",
        ),
        _sample(
            "anion-gap-typical",
            "anion_gap",
            [
                {"name": "sodium", "value": "140", "unit": "meq/L"},
                {"name": "chloride", "value": "104", "unit": "meq/L"},
                {"name": "bicarbonate", "value": "24", "unit": "meq/L"},
            ],
            "12.0 meq/L",
        ),
        _sample(
            "vanco-80",
            "vancomycin_loading_dose",
            [{"name": "weight_kg", "value": "80", "unit": "kg"}],
            "2000 mg",
        ),
    ]
    return Task(dataset=samples, solver=[generate()], scorer=cce_scorer())


if __name__ == "__main__":
    # A quick smoke check that does not require a model provider.
    from cce_scorer import score_model_text

    demo = score_model_text(
        "bmi",
        [
            {"name": "weight_kg", "value": "70", "unit": "kg"},
            {"name": "height_cm", "value": "175", "unit": "cm"},
        ],
        json.dumps({"outputs": [{"name": "bmi", "value": "22.9", "unit": "kg/m2"}]}),
    )
    print(json.dumps({"value": demo["value"], "status": demo["status"]}, indent=2))
