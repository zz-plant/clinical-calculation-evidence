# Comparing two implementations on 12 synthetic cases

Run from the CCE checkout. [clincalc 0.6.1](https://pypi.org/project/clincalc/0.6.1/) runs in a temporary uv environment. The comparison reads local CCE vectors and uses the installed calculator offline. No provider key is needed.

```sh
uv run --no-project --python 3.12 --no-build --with clincalc==0.6.1 python integrations/clincalc/compare.py --check
```

Omit `--check` to print the CSV without comparing it to [the snapshot](results.csv). Use `--json` instead to include the inputs, CCE rule digest and the reference returned by clincalc for each computed value.

| Strict comparison | Cases | What to inspect |
|---|---:|---|
| Match | 6 | Includes all three Cockcroft–Gault controls. |
| Precision mismatch | 3 | The eGFR calls returned integers. CCE specifies one decimal place. |
| Value mismatch | 2 | At a BMI of 20.05, CCE rounds half-even to 20.0 and clincalc returns 20.1. For Bazett QTc, CCE expects 516.4 ms and clincalc returns 516.0. |
| Input rejected | 1 | The BMI lower-bound vector falls outside clincalc’s weight range. No candidate went to CCE. |

The adapter uses twelve named cases in directly corresponding units. It supplies CCE output names and unit codes, so it tests numerical results only. The returned column preserves the Python binding’s numeric string, including a trailing zero when present. Places counts digits in that string. The binding may have already rounded a value. CCE’s strict verdict remains unchanged.

These deliberately selected boundary cases cannot estimate an error rate. Differences in rounding, display precision or input domains can explain disagreements. Neither clinical correctness nor the cause of a difference follows from these results. Synthetic evaluation only. CCE rules await clinician review.
