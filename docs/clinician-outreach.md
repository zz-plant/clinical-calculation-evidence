# Clinician-engineer outreach

Goal: recruit 3 to 5 licensed clinicians or physician-engineers to review
narrow slices of the 16 reference rules. The format and vectors are engineering
artifacts; the rule citations, rounding policies, domains, and expected outputs
need clinician sign-off before anyone calls them clinically reviewed. No real
patient data is involved.

## What to ask for

Two rules per reviewer, about 30 minutes:

- `egfr_ckd_epi_2021`: does the citation, input domain, rounding policy, and
  expected result match the 2021 CKD-EPI equation as used in your practice?
- `cockcroft_gault`: are the units, sex coefficient, rounding policy, and
  domain bounds correct for adult creatinine clearance?
- `pediatric_mg_kg_dose`: does the weight-based dosing rule match the cited
  source, including any maximum single dose or rounding limit?
- `qtc_bazett` / `qtc_fridericia`: are the units, heart-rate handling, and
  rounding limits correct?

Ask the reviewer to record role, date, scope, and any required changes in
[issue #6](https://github.com/zz-plant/clinical-calculation-evidence/issues/6)
or a PR. With their permission, list them in `GOVERNANCE.md` and the rule
manifest. Do not record a name without consent.

## What the reviewer gets

- The rule list with citations and rounding policies: [`../rules/README.md`](../rules/README.md)
- A browser replay inspector for a failing pediatric weight-based dose calculation:
  https://zz-plant.github.io/clinical-calculation-evidence/replay/
- A live isolated replay container (Python checker, network disabled):
  https://clinical-calculation-evidence-edge.kanavj.workers.dev
- The rule core and vectors: `src/cce/rules.py`, `vectors/`, `schema/cce-v0.schema.json`

## Outreach template

Subject: 30-minute review of two clinical calculation rules

> Hi [name] — I am building an open-source evidence format for clinical
> calculations. Each result records the cited rule, exact decimal arithmetic,
> units, rounding policy, expected and candidate outputs, and a replayable
> failure token.
>
> I am looking for licensed clinicians or physician-engineers to review two
> rules each. For example, `egfr_ckd_epi_2021` and `cockcroft_gault`: does the
> citation, input domain, rounding policy, and expected output match the
> published equation as you use it? The rules are engineering fixtures today
> and remain unreviewed until a clinician signs off.
>
> This is not clinical validation and uses no real patient data. It would take
> about 30 minutes: read the two rule entries, check the vectors or replay
> inspector, and leave written notes. With your permission I would credit your
> name and role in the review record, or keep it anonymous.
>
> Rules: https://github.com/zz-plant/clinical-calculation-evidence/blob/main/rules/README.md
> Replay: https://zz-plant.github.io/clinical-calculation-evidence/replay/
> Thanks — [your name]

## Follow-up

If there is no reply, send one short follow-up after a week with a single
specific question (for example: "Does your practice use race-free 2021 CKD-EPI
for eGFR, and should the rule reject inputs outside the adult domain?"). Do
not send bulk mail. Track responses in issue #6.
