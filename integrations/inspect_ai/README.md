# Inspect AI integration

The installed package exposes `cce.inspect_scorer` (registered as an `inspect_ai` entry point). The standalone `cce_scorer.py` helper in this folder mirrors the dependency-free core for use without installing the package. It provides:

- `score_calculation(rule_id, inputs, candidate_outputs)` — dependency-free core
  that returns `{value, status, reason_codes, explanation, record}`.
- `score_model_text(rule_id, inputs, model_text)` — parses JSON from model text
  and grades it.
- `cce_scorer()` — an Inspect AI `Scorer` (available when `inspect-ai` is
  installed) that returns `1.0` for a verified calculation, `0.0` otherwise, and
  attaches the verdict, witness, and provenance to `Score.metadata`.

## Install

```sh
pip install "clinical-calculation-evidence[inspect]"
```

## Usage

Put the case in sample metadata and let the model answer with candidate JSON:

```python
from inspect_ai import Task, task
from inspect_ai.dataset import Sample
from inspect_ai.solver import generate
from cce.inspect_scorer import cce_scorer

@task
def my_task():
    return Task(
        dataset=[
            Sample(
                input="Compute BMI for weight 70 kg and height 175 cm. Reply with JSON.",
                target="22.9 kg/m2",
                metadata={
                    "rule_id": "bmi",
                    "inputs": [
                        {"name": "weight_kg", "value": "70", "unit": "kg"},
                        {"name": "height_cm", "value": "175", "unit": "cm"},
                    ],
                },
            )
        ],
        solver=[generate()],
        scorer=cce_scorer(),
    )
```

Expected model output:

```json
{"outputs": [{"name": "bmi", "value": "22.9", "unit": "kg/m2"}]}
```

On failure, `Score.metadata["witness"]` carries a replayable `cce1_...` token
that can be re-executed with `cce replay TOKEN`.

See `example_task.py` for a runnable three-sample task, or `medcalc_slice.py`
for a 32-case MedCalc-style slice covering all 16 CCE rules (runnable via
`inspect eval integrations/inspect_ai/medcalc_slice.py --model <provider/model>`
or offline via `python3 integrations/inspect_ai/medcalc_slice.py`).
