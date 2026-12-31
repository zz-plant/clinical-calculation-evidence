# Review a rule

For licensed clinicians and physician-engineers. The format and the test cases are engineering work; the citations, rounding, input limits and expected results need a clinician to check them. All data is made up.

## What to check

Pick one rule to review.

- `egfr_ckd_epi_2021`: do the citation, input limits, rounding and expected result match the 2021 CKD-EPI equation as your practice uses it?
- `cockcroft_gault`: are the units, sex coefficient, rounding and input limits right for adult creatinine clearance?
- `pediatric_mg_kg_dose`: is a dose per kilogram with a maximum single dose computed and rounded the way you would do it?
- `qtc_bazett` and `qtc_fridericia`: are the units, heart-rate handling and rounding right?

## Where to look

- The rules, with their citations and rounding: [`../rules/README.md`](../rules/README.md)
- A failing pediatric dose, opened in the browser: https://zz-plant.github.io/clinical-calculation-evidence/replay/?example=pediatric
- The code and test cases: `src/cce/rules.py`, `vectors/`

## How to record it

Use the [review template](https://github.com/zz-plant/clinical-calculation-evidence/issues/new?template=clinical_review.md) to record the version, digest, your role, date, scope and decision. Include only synthetic cases. See [the review process](../rules/README.md#review-one-rule) for how the public status is recorded separately from the rule manifest.
