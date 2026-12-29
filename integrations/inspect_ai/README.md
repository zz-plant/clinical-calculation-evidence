# Inspect AI integration

The installed package exposes `cce.inspect_scorer` (registered as an `inspect_ai` entry point). The standalone `cce_scorer.py` helper in this folder mirrors the dependency-free core for use without installing the package. It provides:

- `score_calculation(rule_id, inputs, candidate_outputs)` — dependency-free core
  that returns `{value, status, reason_codes, explanation, record}`.
- `score_model_text(rule_id, inputs, model_text)` — parses JSON from model text
  and grades it.
- `cce_scorer()` — an Inspect AI `Scorer` (available when `inspect-ai` is
  installed) that returns `1.0` for a verified calculation, `0.0` otherwise, and
  attaches the verdict, witness, and provenance to `Score.metadata`.

## Install the signed release wheel

Use Python 3.11.5 or later in a virtual environment. The Inspect extra installs the scorer dependencies.

```sh
python -m pip install "clinical-calculation-evidence[inspect] @ https://github.com/zz-plant/clinical-calculation-evidence/releases/download/v0.1.4/clinical_calculation_evidence-0.1.4-py3-none-any.whl"
```

## Usage

Save this task as `dose_task.py`. It uses the same synthetic 44 lb case as the [token inspector](https://zz-plant.github.io/clinical-calculation-evidence/replay/?example=pediatric). The example tests unit conversion and rounding only. The rule awaits clinician review and is not dosing guidance.

```python
from inspect_ai import Task, task
from inspect_ai.dataset import Sample
from inspect_ai.solver import generate
from cce.inspect_scorer import cce_scorer

@task
def dose_task():
    return Task(
        dataset=[
            Sample(
                input=(
                    "Synthetic arithmetic test. Convert 44 lb to kg, multiply by "
                    "15 mg/kg, cap at 1000 mg and round to the nearest whole mg. "
                    'Reply only with {"outputs":[{"name":"dose","value":"<number>","unit":"mg"}]}.'
                ),
                target="299 mg",
                metadata={
                    "rule_id": "pediatric_mg_kg_dose",
                    "inputs": [
                        {"name": "weight_kg", "value": "44", "unit": "[lb_av]"},
                        {"name": "dose_per_kg", "value": "15", "unit": "mg/kg"},
                        {"name": "max_single_dose", "value": "1000", "unit": "mg"},
                    ],
                },
            )
        ],
        solver=[generate()],
        scorer=cce_scorer(),
    )
```

Run `inspect eval dose_task.py --model <provider/model>` with a configured provider. This JSON response scores 1.0.

```json
{"outputs": [{"name": "dose", "value": "299", "unit": "mg"}]}
```

To reproduce the unit mix-up without a provider, run this beside `dose_task.py`.

```python
from dose_task import dose_task
from cce.inspect_scorer import score_model_text

sample = dose_task().dataset[0]
answer = '{"outputs":[{"name":"dose","value":"660","unit":"mg"}]}'
result = score_model_text(**sample.metadata, model_text=answer)
print(result["reason_codes"])  # ['value_mismatch']
print(result["record"]["witness"]["replay_token"])
```

Run `cce replay TOKEN` with the printed token. Exit code 1 is expected here because the replay reproduces the mismatch. In an Inspect evaluation, the same mismatch scores 0.0 and the token is in `Score.metadata["witness"]["replay_token"]`.

See `example_task.py` for a runnable three-sample task, or `medcalc_slice.py`
for a 32-case MedCalc-style slice covering all 16 CCE rules (runnable via
`inspect eval integrations/inspect_ai/medcalc_slice.py --model <provider/model>`
or offline via `python3 integrations/inspect_ai/medcalc_slice.py`).
