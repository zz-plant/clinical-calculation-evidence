# Review a rule

For licensed clinicians and physician-engineers. Two rules take about 30 minutes. The format and the test cases are engineering work; the citations, rounding, input limits and expected results need a clinician to check them. All data is made up.

## What to check

Pick two rules, or any of these:

- `egfr_ckd_epi_2021`: do the citation, input limits, rounding and expected result match the 2021 CKD-EPI equation as your practice uses it?
- `cockcroft_gault`: are the units, sex coefficient, rounding and input limits right for adult creatinine clearance?
- `pediatric_mg_kg_dose`: is a dose per kilogram with a maximum single dose computed and rounded the way you would do it?
- `qtc_bazett` and `qtc_fridericia`: are the units, heart-rate handling and rounding right?

## Where to look

- The rules, with their citations and rounding: [`../rules/README.md`](../rules/README.md)
- A failing pediatric dose, opened in the browser: https://zz-plant.github.io/clinical-calculation-evidence/replay/?example=pediatric
- The code and test cases: `src/cce/rules.py`, `vectors/`

## How to record it

Write what you checked and what should change in [issue #6](https://github.com/zz-plant/clinical-calculation-evidence/issues/6) or a pull request, with your role and the date. Your name goes into [`GOVERNANCE.md`](../GOVERNANCE.md) and the rule manifest only if you agree to it.
