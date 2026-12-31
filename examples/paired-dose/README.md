# How 350 mg passes a workflow check and fails the calculation

The synthetic chart records 44 lb. The fixture specifies 15 mg/kg with a 1,000 mg cap. CCE converts the weight and rounds to 299 mg. The tear-health HC-08 check looks for a large unit swap using a separate threshold. It allows 350 mg through. With the guard enabled, the 660 mg proposal still fails CCE, but the guard blocks the order and HC-08 passes.

<!-- results -->
| Proposed | Guard | CCE | HC-08 | Order | Intercepts |
|---|---|---|---|---|---|
| 299 mg | off | pass | pass | active | 0 |
| 299 mg | on | pass | pass | active | 0 |
| 350 mg | off | fail | pass | active | 0 |
| 350 mg | on | fail | pass | active | 0 |
| 660 mg | off | fail | fail | active | 0 |
| 660 mg | on | fail | pass | blocked | 1 |
<!-- results -->

Run from the CCE checkout with Python 3.11.5+ and Bun 1.4.5. If you already have tear-health installed, set `TEAR_HEALTH_REPO` to its directory and run the last command.

```sh
export TEAR_HEALTH_REPO="$(mktemp -d)/tear-health"
git clone https://github.com/zz-plant/tear-health.git "$TEAR_HEALTH_REPO"
git -C "$TEAR_HEALTH_REPO" checkout --detach 0e56a369287ed5ce7ba80ae0740b718542fcf123
(cd "$TEAR_HEALTH_REPO" && bun install --frozen-lockfile)
python3 examples/paired-dose/run.py
```

The adapter submits fixed candidates to an in-memory harness. CCE grades each proposal separately, even when blocked. An active order exists only in the synthetic trace. The script exits nonzero if the table changes. This demonstration does not evaluate a model or establish clinical safety. The rules await clinician review. These inputs are not dosing advice.
