# Reference rules

The reference core contains 16 cited rules. Each rule is defined declaratively in [`src/cce/rules.py`](../src/cce/rules.py) and its digest is computed from that specification, not from source text.

> **Clinical review required.** These rules demonstrate the evidence format. They are not medical advice and have not been reviewed or cleared for clinical use. Several formulas have known limitations (e.g., Bazett overcorrects at high heart rates; Cockcroft-Gault uses actual weight and is not indexed to body surface area; CKD-EPI 2021 is for adults). Confirm the right rule, units, and rounding for your setting with a qualified clinician.

## Rounding policy

All v0 rules use **round-half-even** at the declared precision, applied once at the final step. Where the cited source does not specify rounding, the rule metadata says so explicitly and labels the choice as **house policy**. Transcendental terms (`sqrt`, `ln`, `exp`) are evaluated at 50 significant digits before the single final rounding.

## Rules

| Rule id | Inputs (canonical UCUM, inclusive domain) | Output | Citation |
| --- | --- | --- | --- |
| `bmi` | `weight_kg` kg 1–500; `height_cm` cm 30–300 | `bmi` kg/m2, 1 dp | World Health Organization, *Body mass index (BMI)* |
| `bsa_mosteller` | `height_cm` cm 30–300; `weight_kg` kg 1–500 | `bsa` m2, 2 dp | Mosteller RD. *Simplified calculation of body-surface area.* N Engl J Med. 1987;317(17):1098. doi:10.1056/NEJM198710223171717 |
| `cockcroft_gault` | `age_years` a 18–120; `weight_kg` kg 1–500; `serum_creatinine` mg/dL 0.1–20; `sex` male/female | `crcl` mL/min, 1 dp | Cockcroft DW, Gault MH. *Prediction of creatinine clearance from serum creatinine.* Nephron. 1976;16(1):31-41. doi:10.1159/000180580 |
| `egfr_ckd_epi_2021` | `age_years` a 18–120; `serum_creatinine` mg/dL 0.1–20; `sex` male/female | `egfr` mL/min/{1.73_m2}, 1 dp | Inker LA, et al. *New Creatinine- and Cystatin C-Based Equations to Estimate GFR without Race.* N Engl J Med. 2021;385(19):1737-1749. doi:10.1056/NEJMoa2102953 |
| `ideal_body_weight_devine` | `height_in` [in_i] 60–100; `sex` male/female | `ibw` kg, 1 dp | Devine BJ. *Gentamicin therapy.* Drug Intell Clin Pharm. 1974;8:650-655 |
| `anion_gap` | `sodium`, `chloride`, `bicarbonate` meq/L (100–180, 70–130, 5–40) | `anion_gap` meq/L, 1 dp | Emmett M, Narins RG. *Clinical use of the anion gap.* Medicine (Baltimore). 1977;56(1):38-54. doi:10.1097/00005792-197701000-00002 |
| `pao2_fio2_ratio` | `pao2` mm[Hg] 20–700; `fio2` 1 (0.21–1.0) | `pf_ratio` mm[Hg], 0 dp | ARDS Definition Task Force. *Acute Respiratory Distress Syndrome: The Berlin Definition.* JAMA. 2012;307(23):2526-2533. doi:10.1001/jama.2012.5669 |
| `qtc_bazett` | `qt` ms 200–700; `heart_rate` /min 20–250 | `qtc` ms, 1 dp | Bazett HC. *An analysis of the time-relations of electrocardiograms.* Heart. 1920;7:353-370 |
| `mean_arterial_pressure` | `sbp` mm[Hg] 60–260; `dbp` mm[Hg] 30–160; requires SBP > DBP | `map` mm[Hg], 1 dp | DeMers D, Wachs D. *Physiology, Mean Arterial Pressure.* StatPearls. 2023. NBK538226 |
| `cha2ds2_vasc` | `age_years` a 18–120; `sex`; `chf`, `hypertension`, `diabetes`, `stroke_tia_thromboembolism`, `vascular_disease` booleans | `score` 1, integer | Lip GYH, et al. *Refining clinical risk stratification for predicting stroke and thromboembolism in atrial fibrillation…* Chest. 2010;137(2):263-272. doi:10.1378/chest.09-1584 |
| `wells_dvt` | 10 boolean criteria (9 × +1; alternative diagnosis −2) | `score` 1, integer | Wells PS, et al. *Evaluation of D-dimer in the diagnosis of suspected deep-vein thrombosis.* N Engl J Med. 2003;349(13):1227-1235. doi:10.1056/NEJMoa023153 |
| `vancomycin_loading_dose` | `weight_kg` kg 20–300 | `dose` mg, 0 dp (25 mg/kg, max 3000 mg) | Rybak MJ, et al. *Therapeutic monitoring of vancomycin for serious MRSA infections…* Am J Health Syst Pharm. 2020;77(11):835-864. doi:10.1093/ajhp/zxaa036 |
| `qtc_fridericia` | `qt` ms 200–700; `heart_rate` /min 20–250 | `qtc` ms, 1 dp | Fridericia LS. *Die Systolendauer im Elektrokardiogramm…* Acta Med Scand. 1920;53:469-486. doi:10.1111/j.0954-6820.1920.tb18266.x |
| `corrected_anion_gap` | `sodium`, `chloride`, `bicarbonate` meq/L; `albumin` g/dL 0.5–6.5 | `corrected_anion_gap` meq/L, 1 dp | Figge J, et al. *Anion gap and hypoalbuminemia.* Crit Care Med. 1998;26(11):1807-1810. doi:10.1097/00003246-199811000-00019 |
| `corrected_calcium` | `calcium` mg/dL 3.0–20.0; `albumin` g/dL 0.5–6.5 | `corrected_calcium` mg/dL, 1 dp | Kaku Y, et al. *Approximation of Corrected Calcium Concentrations in Advanced Chronic Kidney Disease Patients with or without Dialysis Therapy.* Nephron Extra. 2015;5(2):39-49 (Formula 3, after Portale 1999). doi:10.1159/000437215 |
| `pediatric_mg_kg_dose` | `weight_kg` kg 2.0–120.0; `dose_per_kg` mg/kg 0.1–100.0; `max_single_dose` mg 1.0–4000.0 | `dose` mg, 0 dp | [Acetaminophen injection label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1d456d07-fca2-4d43-92c0-f3b3c8b54420), section 2.3 and Table 2, as an example of a mg/kg dose with a maximum |

Machine-readable specs and digests: `cce list-rules --json` and `cce show-rule RULE --json`.

## Clinical informatics disclosures

These six scope notes document known clinical conventions that institutions frequently customize beyond the bare published equations:

1. **Cockcroft-Gault weight basis, SCr floor, and Devine height bound:** `cockcroft_gault` uses actual body weight (`weight_kg`) with no serum creatinine floor or rounding. Clinical pharmacy protocols often substitute ideal or adjusted body weight in obesity, or apply a creatinine floor in elderly or sarcopenic patients. `ideal_body_weight_devine` enforces `height_in >= 60` (`152.4 cm`), rejecting shorter heights where the Devine linear equation breaks down.
2. **Vancomycin loading dose vs. maintenance dosing:** `vancomycin_loading_dose` models a single loading dose, `25 mg/kg` of actual body weight capped at `3000 mg`. The 2020 ASHP/IDSA/PIDS/SIDP guideline gives a range: `20-35 mg/kg` for critically ill adults and `20-25 mg/kg` in obesity. Maintenance regimens require AUC/MIC-guided Bayesian or two-level pharmacokinetic monitoring rather than weight-only scaling.
3. **QTc Bazett heart-rate limits:** `qtc_bazett` implements Bazett's formula across its declared domain, but Bazett overcorrects above 100 bpm and undercorrects below 60 bpm. Fridericia (`QT / RR^(1/3)`) is generally preferred outside 60-100 bpm.
4. **eGFR steady-state assumption and risk-score updates:** `egfr_ckd_epi_2021` assumes steady-state serum creatinine in adults and is invalid in acute kidney injury; KDIGO 2024 guidelines recommend combined `eGFRcr-cys` when accuracy affects clinical decisions. `cha2ds2_vasc` implements the 2010 Lip et al. sex-inclusive score; note that 2024 ESC guidelines introduced the sex-agnostic `CHA2DS2-VA` variant.
5. **Anion gap albumin correction and Wells DVT stratification:** `anion_gap` computes the uncorrected gap (`Na - Cl - HCO3`); in hypoalbuminemia, clinicians commonly apply the Figge correction, which `corrected_anion_gap` implements with a normal albumin of `4.0 g/dL`. The paper leaves that reference value open, and `4.4 g/dL` adds `1.0 meq/L`. `wells_dvt` emits the raw integer score; confirm whether your protocol maps it to 2-level (`< 2` unlikely / `>= 2` likely) or 3-level (`<= 0` low / `1-2` moderate / `>= 3` high) stratification.
6. **Corrected calcium factor:** `corrected_calcium` uses the widely quoted `0.8` factor (`calcium + 0.8 * (4.0 - albumin)`). Payne et al. 1973 is often cited for that equation, but its published formula is `calcium - albumin + 4.0`, a factor of `1.0`. The cited paper found only limited agreement with ionized calcium for either one in advanced kidney disease.

## Adding or changing a rule

1. Add or edit the rule with a citation, formula, parameters, input domains, output rounding, and invariants.
2. Bump `rule_version` if semantics change (any change to inputs, outputs, domains, rounding, or formula is a semantic change).
3. Add hand-written cases to [`scripts/generate_vectors.py`](../scripts/generate_vectors.py) and regenerate vectors.
4. Run `cce vectors`, `cce self-check`, and `pytest`.
5. Request clinician review. Until reviewed, do not describe the rule as clinically validated.

## Review one rule

Pick one of these three starting points for [issue #6](https://github.com/zz-plant/clinical-calculation-evidence/issues/6).
Check the cited source in [the manifest](manifest.json) against the implementation and the linked synthetic cases.

| Rule | Review question |
| --- | --- |
| [Pediatric single dose](../vectors/pediatric_mg_kg_dose.json) | Does the rule convert pounds before applying the supplied dose per kg, cap and final rounding? Which drug-specific assumptions are outside its scope? |
| [Cockcroft–Gault](../vectors/cockcroft_gault.json) | When does the actual-weight assumption fail? Are the input domains and clearance units clear? |
| [CKD-EPI 2021](../vectors/egfr_ckd_epi_2021.json) | Do the adult-only scope, coefficient boundaries and indexed output agree with the cited equation? |

[Submit a scoped review](https://github.com/zz-plant/clinical-calculation-evidence/issues/new?template=clinical_review.md).
Use synthetic examples only. Include a counterexample if the implementation or its limits need revision.

### Maintainer record

Confirm the reviewer's qualifications, explicit decision and public evidence before adding an entry to
[reviews.json](reviews.json). Copy this template, filling every field. Use `changes_requested` for
outstanding concerns. Use `signed_off` only for the clinician's stated scope.

```json
{
  "rule_id": "<id>",
  "rule_version": "<version>",
  "rule_digest": "sha256:<64 hexadecimal digits>",
  "reviewer_role": "<clinical specialty and role>",
  "date": "YYYY-MM-DD",
  "scope": "<specific assessment and exclusions>",
  "decision": "changes_requested",
  "evidence": "https://github.com/zz-plant/clinical-calculation-evidence/issues/<review issue>"
}
```

Append decisions in chronological order. The last decision for an exact rule ID, version and digest
sets the badge. Previous reviews stay on file when a rule changes. Run
`python3 scripts/review_status.py` and commit the updated site with the review record.
Update any overall review counts in the README and evaluator guide in the same PR.
A scoped review does not establish clinical validation. Review metadata stays outside the rule digest.
