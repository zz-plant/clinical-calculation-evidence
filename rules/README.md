# Reference rules

The reference core contains 12 cited rules. Each rule is defined declaratively in [`src/cce/rules.py`](../src/cce/rules.py) and its digest is computed from that specification, not from source text.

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

Machine-readable specs and digests: `cce list-rules --json` and `cce show-rule RULE --json`.

## Adding or changing a rule

1. Add or edit the rule with a citation, formula, parameters, input domains, output rounding, and invariants.
2. Bump `rule_version` if semantics change (any change to inputs, outputs, domains, rounding, or formula is a semantic change).
3. Add hand-written cases to [`scripts/generate_vectors.py`](../scripts/generate_vectors.py) and regenerate vectors.
4. Run `cce vectors`, `cce self-check`, and `pytest`.
5. Request clinician review. Until reviewed, do not describe the rule as clinically validated.
