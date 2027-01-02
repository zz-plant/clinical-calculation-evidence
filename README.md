# Clinical Calculation Evidence

[![ci](https://github.com/zz-plant/clinical-calculation-evidence/actions/workflows/ci.yml/badge.svg)](https://github.com/zz-plant/clinical-calculation-evidence/actions/workflows/ci.yml)
[![license](https://img.shields.io/badge/license-Apache--2.0-green)](LICENSE)

**Check a model’s calculation against a versioned formula.** CCE records the inputs, units, rounding steps and verdict so someone else can replay the calculation offline.

[Inspect a dose mismatch](https://zz-plant.github.io/clinical-calculation-evidence/replay/?example=pediatric) · [Run in a container](https://cce.kanav.net/) · [Read the spec](spec/spec.md) · [Review a rule](rules/README.md#review-one-rule)

[Read a sample calculation audit](https://zz-plant.github.io/clinical-calculation-evidence/sample-report.html) · [Download the one-page PDF](docs/sample-report.pdf)

## Can you prove the dose is right?

A synthetic chart says **44 lb**. The model treats the number as kilograms. Both answers look like doses in mg, so checking the output unit alone misses the mistake.

| | Versioned rule | Model |
| --- | ---: | ---: |
| Weight used | 44 lb converted to kg | 44 kg |
| Calculation | 19.958… kg × 15 mg/kg | 44 kg × 15 mg/kg |
| Rounded result | **299 mg** | **660 mg** |

The verdict is `fail` with reason `value_mismatch`. The replay token carries the original unit so a reviewer can reproduce the difference.

> Synthetic evaluation only. The 16 reference rules await clinician review. This example tests arithmetic and provides no dosing guidance. [Status and safety](#status-and-safety)

**Terms:** A **CCE record** is the calculation receipt. A **witness** is the failing case plus its `cce1_` replay code. **UCUM** is the standard medical unit-code system (`mg/kg`, `[lb_av]`). **Provenance** means where the number came from: rule version, inputs, checker and digests. **MCP** is the Model Context Protocol.

<details>
<summary>See the formula, verdict and original input</summary>

[![The record of the wrong dose, with three numbered marks. 1: the formula, weight times dose per kilogram, up to a maximum, with its source below. 2: the expected 299 mg beside the answer given, 660 mg. 3: the weight, 44, with its unit, pounds.](assets/replay-pediatric-dose.png)](https://zz-plant.github.io/clinical-calculation-evidence/replay/?example=pediatric)

</details>

## Quickstart

In a Python 3.11.5+ virtual environment, install the [signed v0.1.6 release](https://github.com/zz-plant/clinical-calculation-evidence/releases/tag/v0.1.6) with the Inspect AI extra.

```sh
python -m pip install "clinical-calculation-evidence[inspect] @ https://github.com/zz-plant/clinical-calculation-evidence/releases/download/v0.1.6/clinical_calculation_evidence-0.1.6-py3-none-any.whl"
```

Run the same example in Python. Measurements are decimal strings.

```python
from cce.inspect_scorer import score_calculation

score = score_calculation(
    rule_id="pediatric_mg_kg_dose",
    inputs=[
        {"name": "weight_kg", "value": "44", "unit": "[lb_av]"},
        {"name": "dose_per_kg", "value": "15", "unit": "mg/kg"},
        {"name": "max_single_dose", "value": "1000", "unit": "mg"},
    ],
    candidate_outputs=[{"name": "dose", "value": "660", "unit": "mg"}],
)
verdict = score["record"]["verdict"]
print(verdict["status"], verdict["reason_codes"], verdict["expected"][0]["value"])
# fail ['value_mismatch'] 299
```

Run `cce vectors` to check all 128 synthetic cases. Those tests measure conformance to the declared rules. They cannot establish clinical correctness.

## Inspect AI integration

Inspect AI is an open-source LLM evaluation framework. Import `cce_scorer` from `cce.inspect_scorer` and pass `scorer=cce_scorer()` to your task. Inspect stores the record in `Score.metadata`. The [runnable task](integrations/inspect_ai/README.md) uses the same 44 lb input.

## Use CCE in your pipeline

| Goal | Start here |
| --- | --- |
| Reproduce a failure | `cce replay <token>` runs a `cce1_` worked example offline. [Inspect a complete record](examples/record_bmi_wrong.json). |
| Implement a checker | [JSON Schema](schema/cce-v0.schema.json) · [vectors](vectors/) · [adoption guide](spec/adopting.md) |
| Compare implementations | [Twelve clincalc cases](integrations/clincalc/) show six matches, three precision differences, two value differences and one rejected input. |
| Connect a chart | [FHIR R4 and W3C PROV mappings](spec/mappings.md) · [synthetic FHIR example](examples/fhir_provenance.json) |
| Evaluate a model | [32-case Inspect slice](integrations/inspect_ai/medcalc_slice.py) · [evaluator guide](docs/for-evaluators.md) |

### Run the latest source

Use a checkout for the current adapters: MCP (Model Context Protocol), SARIF (code-scanning reports), OpenTelemetry (trace export) and model tools. These commands run from the repository root after setup.

```sh
git clone https://github.com/zz-plant/clinical-calculation-evidence
cd clinical-calculation-evidence
./scripts/bootstrap.sh
. .venv/bin/activate
cce self-check
cce sarif --record examples/record_bmi_wrong.json
```

Run `cce mcp` over stdio or `cce mcp --http-port 8765` for local HTTP. See [the implementation reference](docs/implementation.md) for the rule catalog, design decisions and repository map.

## Where this fits

| Project | Question |
| --- | --- |
| [CCE](https://github.com/zz-plant/clinical-calculation-evidence) | Did the calculation use the right units, formula and rounding? |
| [tear-health](https://github.com/zz-plant/tear-health) | Did the agent recheck the chart before acting on a stale result? |
| [cedar-never-allow](https://github.com/zz-plant/cedar-never-allow) | Could a Cedar policy permit an action that should always be denied? |

[Compare six synthetic dose orders](https://github.com/zz-plant/clinical-calculation-evidence/tree/main/examples/paired-dose) to see how `350 mg` for a `44 lb` child passes `tear-health`'s coarse unit-swap check while failing `CCE`'s exact `299 mg` rule.

Run both MCP servers side by side (`cce` for exact decimal and UCUM math; `tear-health-fhir` for chart state and order gating):

```json
{
  "mcpServers": {
    "cce": {
      "command": "cce",
      "args": ["mcp"]
    },
    "tear-health-fhir": {
      "command": "bun",
      "args": ["run", "/path/to/tear-health/src/cli/index.ts", "fhir-mcp", "--base-url", "https://hapi.fhir.org/baseR4", "--state-url", "http://127.0.0.1:9000/state"]
    }
  }
}
```

## Calculation audits and custom rule packs

Send one synthetic calculation, the rule you use and the output you expect. [Scope a verification audit](mailto:kanav@kanav.net?subject=Calculation%20audits%20and%20custom%20rule%20packs&body=Calculation%20%28synthetic%20only%29%3A%0ARule%20and%20units%3A%0AExpected%20output%3A%0A%0ANo%20patient%20data%20or%20credentials.) or email [kanav@kanav.net](mailto:kanav@kanav.net). Keep patient data and credentials out of the request.

## Status and safety

CCE is a draft (`cce/0.1`). It is not medical advice, a medical device, clinical decision support or a clinically validated calculator. Complete clinical, regulatory, privacy and security review before considering patient-care use. Use synthetic data only.

[Review status by rule](https://zz-plant.github.io/clinical-calculation-evidence/#clinical-review) · [Submit a scoped review](https://github.com/zz-plant/clinical-calculation-evidence/issues/new?template=clinical_review.md) · [Issue #6](https://github.com/zz-plant/clinical-calculation-evidence/issues/6)

## Contributing

[Contribution guide](CONTRIBUTING.md) · [Governance](GOVERNANCE.md) · [Compatibility](docs/compatibility.md) · [Security architecture](docs/security-architecture.md) · [SARIF CI example](examples/ci/cce-sarif-gate.yml) · [Apache 2.0 license](LICENSE)
