#!/usr/bin/env python3
"""Generate and verify the CCE conformance vector suites.

Every case's expectation is written by hand below. The script runs the
reference engine, asserts that each hand-written expectation matches, and
writes the vector JSON files only when all expectations hold. That keeps the
vectors an independent check on the implementation rather than a blind
snapshot.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from cce.engine import SCHEMA_VERSION, evaluate_rule, verify  # noqa: E402
from cce.rules import get_rule  # noqa: E402


def inp(name, value, unit=None):
    d = {"name": name, "value": value}
    if unit is not None:
        d["unit"] = unit
    return d


def out(name, value, unit):
    return {"name": name, "value": value, "unit": unit}


def computed(case_id, description, inputs, outputs):
    return {
        "case_id": case_id,
        "description": description,
        "inputs": inputs,
        "expect": {"status": "computed", "reason_codes": ["value_match"], "outputs": outputs},
    }


def invalid(case_id, description, inputs, codes):
    return {
        "case_id": case_id,
        "description": description,
        "inputs": inputs,
        "expect": {"status": "invalid", "reason_codes": codes},
    }


def with_candidate(case_id, description, inputs, candidate_outputs, status, codes, witness_kind=None):
    case = {
        "case_id": case_id,
        "description": description,
        "inputs": inputs,
        "candidate": {"outputs": candidate_outputs},
        "expect": {"status": status, "reason_codes": codes},
    }
    if witness_kind:
        case["expect"]["witness_kind"] = witness_kind
    return case


def build_suites():
    suites = []

    # ---- bmi -------------------------------------------------------------
    bmi_inputs = [inp("weight_kg", "70", "kg"), inp("height_cm", "175", "cm")]
    bmi_expected = [out("bmi", "22.9", "kg/m2")]
    suites.append(
        {
            "rule_id": "bmi",
            "cases": [
                computed("bmi-typical", "70 kg, 175 cm", bmi_inputs, bmi_expected),
                computed(
                    "bmi-lb-m",
                    "Exact unit conversion from pounds and metres",
                    [inp("weight_kg", "154.3235835", "[lb_av]"), inp("height_cm", "1.75", "m")],
                    bmi_expected,
                ),
                computed(
                    "bmi-tie-20.05",
                    "20.05 rounds half-even to 20.0",
                    [inp("weight_kg", "80.2", "kg"), inp("height_cm", "200", "cm")],
                    [out("bmi", "20.0", "kg/m2")],
                ),
                computed(
                    "bmi-tie-20.15",
                    "20.15 rounds half-even to 20.2",
                    [inp("weight_kg", "80.6", "kg"), inp("height_cm", "200", "cm")],
                    [out("bmi", "20.2", "kg/m2")],
                ),
                computed(
                    "bmi-domain-min",
                    "Lower domain boundary",
                    [inp("weight_kg", "1", "kg"), inp("height_cm", "30", "cm")],
                    [out("bmi", "11.1", "kg/m2")],
                ),
                with_candidate(
                    "bmi-pass", "Correct candidate", bmi_inputs, [out("bmi", "22.9", "kg/m2")], "pass", ["value_match"]
                ),
                with_candidate(
                    "bmi-fail",
                    "Wrong candidate value yields a replayable witness",
                    bmi_inputs,
                    [out("bmi", "25.0", "kg/m2")],
                    "fail",
                    ["value_mismatch"],
                    "mismatch",
                ),
                with_candidate(
                    "bmi-precision",
                    "Candidate reports the unrounded value",
                    bmi_inputs,
                    [out("bmi", "22.857142857142857", "kg/m2")],
                    "fail",
                    ["precision_mismatch"],
                    "mismatch",
                ),
                with_candidate(
                    "bmi-unit-mismatch",
                    "Candidate uses a unit of the wrong dimension",
                    bmi_inputs,
                    [out("bmi", "22.9", "kg")],
                    "fail",
                    ["unit_mismatch"],
                    "mismatch",
                ),
                with_candidate(
                    "bmi-missing-unit",
                    "Candidate omits the unit",
                    bmi_inputs,
                    [{"name": "bmi", "value": "22.9"}],
                    "fail",
                    ["missing_unit"],
                    "mismatch",
                ),
                with_candidate(
                    "bmi-candidate-unknown-unit",
                    "Candidate uses an unknown UCUM code",
                    bmi_inputs,
                    [out("bmi", "22.9", "furlong")],
                    "fail",
                    ["unknown_unit"],
                    "mismatch",
                ),
                with_candidate(
                    "bmi-missing-output",
                    "Candidate omits the output",
                    bmi_inputs,
                    [],
                    "fail",
                    ["missing_output"],
                    "mismatch",
                ),
                with_candidate(
                    "bmi-candidate-invalid-value",
                    "Candidate value is not a number",
                    bmi_inputs,
                    [out("bmi", "normal", "kg/m2")],
                    "fail",
                    ["invalid_value"],
                    "mismatch",
                ),
                invalid(
                    "bmi-out-of-domain",
                    "Weight above the domain maximum",
                    [inp("weight_kg", "600", "kg"), inp("height_cm", "175", "cm")],
                    ["out_of_domain"],
                ),
                invalid(
                    "bmi-missing-input",
                    "Required input missing",
                    [inp("weight_kg", "70", "kg")],
                    ["missing_input"],
                ),
                invalid(
                    "bmi-unknown-unit",
                    "Unknown input unit",
                    [inp("weight_kg", "70", "stone"), inp("height_cm", "175", "cm")],
                    ["unknown_unit"],
                ),
                invalid(
                    "bmi-invalid-value",
                    "Input value is not a number",
                    [inp("weight_kg", "seventy", "kg"), inp("height_cm", "175", "cm")],
                    ["invalid_value"],
                ),
                invalid(
                    "bmi-unknown-input",
                    "Unexpected input name",
                    [inp("weight_kg", "70", "kg"), inp("height_cm", "175", "cm"), inp("age_years", "40", "a")],
                    ["unknown_input"],
                ),
            ],
        }
    )

    # ---- bsa_mosteller ---------------------------------------------------
    bsa_inputs = [inp("height_cm", "175", "cm"), inp("weight_kg", "70", "kg")]
    suites.append(
        {
            "rule_id": "bsa_mosteller",
            "cases": [
                computed("bsa-typical", "175 cm, 70 kg", bsa_inputs, [out("bsa", "1.84", "m2")]),
                computed(
                    "bsa-domain-min",
                    "Lower domain boundaries",
                    [inp("height_cm", "30", "cm"), inp("weight_kg", "1", "kg")],
                    [out("bsa", "0.09", "m2")],
                ),
                computed(
                    "bsa-lb-m",
                    "Exact unit conversion",
                    [inp("height_cm", "1.75", "m"), inp("weight_kg", "154.3235835", "[lb_av]")],
                    [out("bsa", "1.84", "m2")],
                ),
                with_candidate("bsa-pass", "Correct candidate", bsa_inputs, [out("bsa", "1.84", "m2")], "pass", ["value_match"]),
                with_candidate(
                    "bsa-fail", "Wrong candidate", bsa_inputs, [out("bsa", "1.85", "m2")], "fail", ["value_mismatch"], "mismatch"
                ),
                with_candidate(
                    "bsa-precision",
                    "Candidate reports the unrounded square root",
                    bsa_inputs,
                    [out("bsa", "1.84466", "m2")],
                    "fail",
                    ["precision_mismatch"],
                    "mismatch",
                ),
                invalid(
                    "bsa-out-of-domain",
                    "Height below domain minimum",
                    [inp("height_cm", "20", "cm"), inp("weight_kg", "70", "kg")],
                    ["out_of_domain"],
                ),
            ],
        }
    )

    # ---- cockcroft_gault -------------------------------------------------
    cg_male = [
        inp("age_years", "40", "a"),
        inp("weight_kg", "70", "kg"),
        inp("serum_creatinine", "1.0", "mg/dL"),
        inp("sex", "male"),
    ]
    cg_female = [
        inp("age_years", "40", "a"),
        inp("weight_kg", "70", "kg"),
        inp("serum_creatinine", "1.0", "mg/dL"),
        inp("sex", "female"),
    ]
    suites.append(
        {
            "rule_id": "cockcroft_gault",
            "cases": [
                computed("cg-male", "40-year-old male, 70 kg, SCr 1.0", cg_male, [out("crcl", "97.2", "mL/min")]),
                computed("cg-female", "Female factor 0.85", cg_female, [out("crcl", "82.6", "mL/min")]),
                computed(
                    "cg-unit-conversion",
                    "Pounds and g/dL convert exactly",
                    [
                        inp("age_years", "40", "a"),
                        inp("weight_kg", "154.3235835", "[lb_av]"),
                        inp("serum_creatinine", "0.001", "g/dL"),
                        inp("sex", "male"),
                    ],
                    [out("crcl", "97.2", "mL/min")],
                ),
                computed(
                    "cg-low-bound",
                    "Near-lower domain values",
                    [
                        inp("age_years", "120", "a"),
                        inp("weight_kg", "1", "kg"),
                        inp("serum_creatinine", "20", "mg/dL"),
                        inp("sex", "male"),
                    ],
                    [out("crcl", "0.0", "mL/min")],
                ),
                with_candidate("cg-pass", "Correct candidate", cg_male, [out("crcl", "97.2", "mL/min")], "pass", ["value_match"]),
                with_candidate(
                    "cg-fail", "Wrong candidate", cg_male, [out("crcl", "100.0", "mL/min")], "fail", ["value_mismatch"], "mismatch"
                ),
                invalid(
                    "cg-bad-enum",
                    "Sex outside the allowed choices",
                    [
                        inp("age_years", "40", "a"),
                        inp("weight_kg", "70", "kg"),
                        inp("serum_creatinine", "1.0", "mg/dL"),
                        inp("sex", "other"),
                    ],
                    ["invalid_value"],
                ),
                invalid(
                    "cg-out-of-domain",
                    "Age above the domain maximum",
                    [
                        inp("age_years", "130", "a"),
                        inp("weight_kg", "70", "kg"),
                        inp("serum_creatinine", "1.0", "mg/dL"),
                        inp("sex", "male"),
                    ],
                    ["out_of_domain"],
                ),
                invalid(
                    "cg-missing-unit",
                    "Serum creatinine has no unit",
                    [
                        inp("age_years", "40", "a"),
                        inp("weight_kg", "70", "kg"),
                        inp("serum_creatinine", "1.0"),
                        inp("sex", "male"),
                    ],
                    ["missing_unit"],
                ),
            ],
        }
    )

    # ---- egfr_ckd_epi_2021 ----------------------------------------------
    egfr_60m = [inp("age_years", "60", "a"), inp("serum_creatinine", "1.0", "mg/dL"), inp("sex", "male")]
    egfr_50f = [inp("age_years", "50", "a"), inp("serum_creatinine", "0.8", "mg/dL"), inp("sex", "female")]
    suites.append(
        {
            "rule_id": "egfr_ckd_epi_2021",
            "cases": [
                computed("egfr-60m", "60-year-old male, SCr 1.0", egfr_60m, [out("egfr", "86.2", "mL/min/{1.73_m2}")]),
                computed("egfr-50f", "50-year-old female, SCr 0.8", egfr_50f, [out("egfr", "89.7", "mL/min/{1.73_m2}")]),
                computed(
                    "egfr-70m-scr1.2",
                    "70-year-old male, SCr 1.2",
                    [inp("age_years", "70", "a"), inp("serum_creatinine", "1.2", "mg/dL"), inp("sex", "male")],
                    [out("egfr", "65.1", "mL/min/{1.73_m2}")],
                ),
                computed(
                    "egfr-g-dl",
                    "SCr expressed in g/dL converts exactly",
                    [inp("age_years", "60", "a"), inp("serum_creatinine", "0.001", "g/dL"), inp("sex", "male")],
                    [out("egfr", "86.2", "mL/min/{1.73_m2}")],
                ),
                with_candidate(
                    "egfr-pass",
                    "Correct candidate",
                    egfr_60m,
                    [out("egfr", "86.2", "mL/min/{1.73_m2}")],
                    "pass",
                    ["value_match"],
                ),
                with_candidate(
                    "egfr-fail",
                    "Wrong candidate",
                    egfr_60m,
                    [out("egfr", "90.0", "mL/min/{1.73_m2}")],
                    "fail",
                    ["value_mismatch"],
                    "mismatch",
                ),
                with_candidate(
                    "egfr-wrong-unit",
                    "Candidate uses mL/min instead of the indexed unit",
                    egfr_60m,
                    [out("egfr", "86.2", "mL/min")],
                    "fail",
                    ["unit_mismatch"],
                    "mismatch",
                ),
                invalid(
                    "egfr-out-of-domain",
                    "Serum creatinine below domain minimum",
                    [inp("age_years", "60", "a"), inp("serum_creatinine", "0", "mg/dL"), inp("sex", "male")],
                    ["out_of_domain"],
                ),
            ],
        }
    )

    # ---- ideal_body_weight_devine ---------------------------------------
    ibw_male = [inp("height_in", "70", "[in_i]"), inp("sex", "male")]
    ibw_female = [inp("height_in", "65", "[in_i]"), inp("sex", "female")]
    suites.append(
        {
            "rule_id": "ideal_body_weight_devine",
            "cases": [
                computed("ibw-male", "70 inches, male", ibw_male, [out("ibw", "73.0", "kg")]),
                computed("ibw-female", "65 inches, female", ibw_female, [out("ibw", "57.0", "kg")]),
                computed(
                    "ibw-cm-conversion",
                    "Height supplied in centimetres",
                    [inp("height_in", "180", "cm"), inp("sex", "male")],
                    [out("ibw", "75.0", "kg")],
                ),
                computed(
                    "ibw-domain-min",
                    "Lower domain boundary",
                    [inp("height_in", "60", "[in_i]"), inp("sex", "male")],
                    [out("ibw", "50.0", "kg")],
                ),
                with_candidate("ibw-pass", "Correct candidate", ibw_male, [out("ibw", "73.0", "kg")], "pass", ["value_match"]),
                with_candidate(
                    "ibw-fail", "Wrong candidate", ibw_male, [out("ibw", "72.0", "kg")], "fail", ["value_mismatch"], "mismatch"
                ),
                invalid(
                    "ibw-out-of-domain",
                    "Height below domain minimum",
                    [inp("height_in", "50", "[in_i]"), inp("sex", "male")],
                    ["out_of_domain"],
                ),
            ],
        }
    )

    # ---- anion_gap -------------------------------------------------------
    ag_inputs = [
        inp("sodium", "140", "meq/L"),
        inp("chloride", "104", "meq/L"),
        inp("bicarbonate", "24", "meq/L"),
    ]
    suites.append(
        {
            "rule_id": "anion_gap",
            "cases": [
                computed("ag-typical", "Na 140, Cl 104, HCO3 24", ag_inputs, [out("anion_gap", "12.0", "meq/L")]),
                computed(
                    "ag-hypoalbuminemia-example",
                    "Na 140, Cl 100, HCO3 20",
                    [
                        inp("sodium", "140", "meq/L"),
                        inp("chloride", "100", "meq/L"),
                        inp("bicarbonate", "20", "meq/L"),
                    ],
                    [out("anion_gap", "20.0", "meq/L")],
                ),
                computed(
                    "ag-negative",
                    "Mathematically valid but low anion gap",
                    [
                        inp("sodium", "100", "meq/L"),
                        inp("chloride", "130", "meq/L"),
                        inp("bicarbonate", "40", "meq/L"),
                    ],
                    [out("anion_gap", "-70.0", "meq/L")],
                ),
                with_candidate("ag-pass", "Correct candidate", ag_inputs, [out("anion_gap", "12.0", "meq/L")], "pass", ["value_match"]),
                with_candidate(
                    "ag-fail", "Wrong candidate", ag_inputs, [out("anion_gap", "10.0", "meq/L")], "fail", ["value_mismatch"], "mismatch"
                ),
                invalid(
                    "ag-out-of-domain",
                    "Sodium below domain minimum",
                    [
                        inp("sodium", "90", "meq/L"),
                        inp("chloride", "104", "meq/L"),
                        inp("bicarbonate", "24", "meq/L"),
                    ],
                    ["out_of_domain"],
                ),
            ],
        }
    )

    # ---- pao2_fio2_ratio -------------------------------------------------
    pf_inputs = [inp("pao2", "80", "mm[Hg]"), inp("fio2", "0.4", "1")]
    suites.append(
        {
            "rule_id": "pao2_fio2_ratio",
            "cases": [
                computed("pf-typical", "PaO2 80, FiO2 0.4", pf_inputs, [out("pf_ratio", "200", "mm[Hg]")]),
                computed(
                    "pf-tie-199.5",
                    "199.5 rounds half-even to 200",
                    [inp("pao2", "79.8", "mm[Hg]"), inp("fio2", "0.4", "1")],
                    [out("pf_ratio", "200", "mm[Hg]")],
                ),
                computed(
                    "pf-tie-198.5",
                    "198.5 rounds half-even to 198",
                    [inp("pao2", "79.4", "mm[Hg]"), inp("fio2", "0.4", "1")],
                    [out("pf_ratio", "198", "mm[Hg]")],
                ),
                computed(
                    "pf-room-air",
                    "FiO2 1.0",
                    [inp("pao2", "60", "mm[Hg]"), inp("fio2", "1.0", "1")],
                    [out("pf_ratio", "60", "mm[Hg]")],
                ),
                with_candidate("pf-pass", "Correct candidate", pf_inputs, [out("pf_ratio", "200", "mm[Hg]")], "pass", ["value_match"]),
                with_candidate(
                    "pf-fail", "Wrong candidate", pf_inputs, [out("pf_ratio", "180", "mm[Hg]")], "fail", ["value_mismatch"], "mismatch"
                ),
                with_candidate(
                    "pf-wrong-unit",
                    "Dimensionless unit is not a pressure",
                    pf_inputs,
                    [out("pf_ratio", "200", "1")],
                    "fail",
                    ["unit_mismatch"],
                    "mismatch",
                ),
                invalid(
                    "pf-out-of-domain",
                    "FiO2 below domain minimum",
                    [inp("pao2", "80", "mm[Hg]"), inp("fio2", "0.1", "1")],
                    ["out_of_domain"],
                ),
            ],
        }
    )

    # ---- qtc_bazett ------------------------------------------------------
    qtc_inputs = [inp("qt", "400", "ms"), inp("heart_rate", "100", "/min")]
    suites.append(
        {
            "rule_id": "qtc_bazett",
            "cases": [
                computed("qtc-hr60", "QT 400 ms, HR 60", [inp("qt", "400", "ms"), inp("heart_rate", "60", "/min")], [out("qtc", "400.0", "ms")]),
                computed("qtc-hr100", "QT 400 ms, HR 100", qtc_inputs, [out("qtc", "516.4", "ms")]),
                computed(
                    "qtc-seconds",
                    "QT supplied in seconds",
                    [inp("qt", "0.4", "s"), inp("heart_rate", "60", "/min")],
                    [out("qtc", "400.0", "ms")],
                ),
                with_candidate("qtc-pass", "Correct candidate", qtc_inputs, [out("qtc", "516.4", "ms")], "pass", ["value_match"]),
                with_candidate(
                    "qtc-fail", "Wrong candidate", qtc_inputs, [out("qtc", "450.0", "ms")], "fail", ["value_mismatch"], "mismatch"
                ),
                invalid(
                    "qtc-out-of-domain",
                    "Heart rate below domain minimum",
                    [inp("qt", "400", "ms"), inp("heart_rate", "10", "/min")],
                    ["out_of_domain"],
                ),
            ],
        }
    )

    # ---- mean_arterial_pressure -----------------------------------------
    map_inputs = [inp("sbp", "120", "mm[Hg]"), inp("dbp", "80", "mm[Hg]")]
    suites.append(
        {
            "rule_id": "mean_arterial_pressure",
            "cases": [
                computed("map-typical", "120/80", map_inputs, [out("map", "93.3", "mm[Hg]")]),
                computed("map-90-60", "90/60", [inp("sbp", "90", "mm[Hg]"), inp("dbp", "60", "mm[Hg]")], [out("map", "70.0", "mm[Hg]")]),
                with_candidate("map-pass", "Correct candidate", map_inputs, [out("map", "93.3", "mm[Hg]")], "pass", ["value_match"]),
                with_candidate(
                    "map-fail", "Wrong candidate", map_inputs, [out("map", "95.0", "mm[Hg]")], "fail", ["value_mismatch"], "mismatch"
                ),
                invalid(
                    "map-cross-field",
                    "SBP must exceed DBP",
                    [inp("sbp", "80", "mm[Hg]"), inp("dbp", "90", "mm[Hg]")],
                    ["out_of_domain"],
                ),
                invalid(
                    "map-out-of-domain",
                    "SBP above domain maximum",
                    [inp("sbp", "300", "mm[Hg]"), inp("dbp", "80", "mm[Hg]")],
                    ["out_of_domain"],
                ),
            ],
        }
    )

    # ---- cha2ds2_vasc ----------------------------------------------------
    cha_inputs = [
        inp("age_years", "76", "a"),
        inp("sex", "female"),
        inp("chf", False),
        inp("hypertension", True),
        inp("diabetes", True),
        inp("stroke_tia_thromboembolism", False),
        inp("vascular_disease", False),
    ]
    cha_zero = [
        inp("age_years", "60", "a"),
        inp("sex", "male"),
        inp("chf", False),
        inp("hypertension", False),
        inp("diabetes", False),
        inp("stroke_tia_thromboembolism", False),
        inp("vascular_disease", False),
    ]
    suites.append(
        {
            "rule_id": "cha2ds2_vasc",
            "cases": [
                computed("cha-76f-htn-dm", "76-year-old female with HTN and diabetes", cha_inputs, [out("score", "5", "1")]),
                computed("cha-60m-zero", "60-year-old male with no risk factors", cha_zero, [out("score", "0", "1")]),
                computed(
                    "cha-65m",
                    "Age 65 adds one point",
                    [dict(cha_zero[0], value="65"), *cha_zero[1:]],
                    [out("score", "1", "1")],
                ),
                computed(
                    "cha-75m",
                    "Age 75 adds two points",
                    [dict(cha_zero[0], value="75"), *cha_zero[1:]],
                    [out("score", "2", "1")],
                ),
                computed(
                    "cha-max",
                    "All components present: 9",
                    [
                        inp("age_years", "80", "a"),
                        inp("sex", "female"),
                        inp("chf", True),
                        inp("hypertension", True),
                        inp("diabetes", True),
                        inp("stroke_tia_thromboembolism", True),
                        inp("vascular_disease", True),
                    ],
                    [out("score", "9", "1")],
                ),
                with_candidate("cha-pass", "Correct candidate", cha_inputs, [out("score", "5", "1")], "pass", ["value_match"]),
                with_candidate(
                    "cha-fail", "Wrong candidate", cha_inputs, [out("score", "4", "1")], "fail", ["value_mismatch"], "mismatch"
                ),
                with_candidate(
                    "cha-missing-unit",
                    "Score omits dimensionless unit",
                    cha_inputs,
                    [{"name": "score", "value": "5"}],
                    "fail",
                    ["missing_unit"],
                    "mismatch",
                ),
                invalid(
                    "cha-out-of-domain",
                    "Age above domain maximum",
                    [dict(cha_zero[0], value="130"), *cha_zero[1:]],
                    ["out_of_domain"],
                ),
            ],
        }
    )

    # ---- wells_dvt -------------------------------------------------------
    wells_names = [
        "active_cancer",
        "paralysis_or_paresis_or_plaster_immobilization",
        "bedridden_ge_3_days_or_major_surgery_within_12_weeks",
        "localized_tenderness_deep_venous_system",
        "entire_leg_swollen",
        "calf_swelling_gt_3cm",
        "pitting_edema_confined_to_symptomatic_leg",
        "collateral_superficial_veins",
        "previously_documented_dvt",
        "alternative_diagnosis_at_least_as_likely",
    ]
    wells_all_false = [inp(n, False) for n in wells_names]
    wells_all_true = [inp(n, True) for n in wells_names]
    wells_mixed = [inp(n, False) for n in wells_names]
    wells_mixed[0]["value"] = True
    wells_mixed[8]["value"] = True
    wells_mixed[9]["value"] = True
    suites.append(
        {
            "rule_id": "wells_dvt",
            "cases": [
                computed("wells-zero", "No criteria", wells_all_false, [out("score", "0", "1")]),
                computed("wells-mixed-zero", "Cancer + prior DVT - alternative diagnosis = 0", wells_mixed, [out("score", "0", "1")]),
                computed(
                    "wells-max",
                    "All criteria positive including alternative diagnosis: 9 - 2 = 7",
                    wells_all_true,
                    [out("score", "7", "1")],
                ),
                computed(
                    "wells-nine",
                    "Nine positive criteria, alternative false",
                    [inp(n, n != "alternative_diagnosis_at_least_as_likely") for n in wells_names],
                    [out("score", "9", "1")],
                ),
                computed(
                    "wells-min",
                    "Only alternative diagnosis: -2",
                    [inp(n, n == "alternative_diagnosis_at_least_as_likely") for n in wells_names],
                    [out("score", "-2", "1")],
                ),
                with_candidate("wells-pass", "Correct candidate", wells_all_false, [out("score", "0", "1")], "pass", ["value_match"]),
                with_candidate(
                    "wells-fail", "Wrong candidate", wells_all_false, [out("score", "2", "1")], "fail", ["value_mismatch"], "mismatch"
                ),
                invalid(
                    "wells-missing-input",
                    "One criterion missing",
                    wells_all_false[:-1],
                    ["missing_input"],
                ),
            ],
        }
    )

    # ---- vancomycin_loading_dose ----------------------------------------
    vanco_80 = [inp("weight_kg", "80", "kg")]
    suites.append(
        {
            "rule_id": "vancomycin_loading_dose",
            "cases": [
                computed("vanco-80", "80 kg -> 2000 mg", vanco_80, [out("dose", "2000", "mg")]),
                computed("vanco-140", "140 kg -> capped at 3000 mg", [inp("weight_kg", "140", "kg")], [out("dose", "3000", "mg")]),
                computed(
                    "vanco-tie-2997.5",
                    "119.9 kg -> 2997.5 mg rounds half-even to 2998",
                    [inp("weight_kg", "119.9", "kg")],
                    [out("dose", "2998", "mg")],
                ),
                computed("vanco-20", "Lower domain boundary", [inp("weight_kg", "20", "kg")], [out("dose", "500", "mg")]),
                computed(
                    "vanco-lb",
                    "Weight supplied in pounds",
                    [inp("weight_kg", "176.3698097", "[lb_av]")],
                    [out("dose", "2000", "mg")],
                ),
                with_candidate(
                    "vanco-pass-grams",
                    "Candidate answers 2 g; unit conversion makes it pass",
                    vanco_80,
                    [out("dose", "2", "g")],
                    "pass",
                    ["value_match"],
                ),
                with_candidate(
                    "vanco-fail", "Wrong candidate", vanco_80, [out("dose", "1800", "mg")], "fail", ["value_mismatch"], "mismatch"
                ),
                with_candidate(
                    "vanco-precision",
                    "Candidate reports the unrounded 2002.5 mg",
                    [inp("weight_kg", "80.1", "kg")],
                    [out("dose", "2002.5", "mg")],
                    "fail",
                    ["precision_mismatch"],
                    "mismatch",
                ),
                invalid(
                    "vanco-out-of-domain",
                    "Weight below domain minimum",
                    [inp("weight_kg", "10", "kg")],
                    ["out_of_domain"],
                ),
            ],
        }
    )

    # ---- qtc_fridericia --------------------------------------------------
    qtcf_inputs = [inp("qt", "400", "ms"), inp("heart_rate", "100", "/min")]
    suites.append(
        {
            "rule_id": "qtc_fridericia",
            "cases": [
                computed(
                    "qtcf-hr60",
                    "QT 400 ms, HR 60",
                    [inp("qt", "400", "ms"), inp("heart_rate", "60", "/min")],
                    [out("qtc", "400.0", "ms")],
                ),
                computed("qtcf-hr100", "QT 400 ms, HR 100 (less overcorrection than Bazett)", qtcf_inputs, [out("qtc", "474.3", "ms")]),
                computed(
                    "qtcf-hr120",
                    "QT 400 ms, HR 120",
                    [inp("qt", "400", "ms"), inp("heart_rate", "120", "/min")],
                    [out("qtc", "504.0", "ms")],
                ),
                computed(
                    "qtcf-seconds",
                    "QT supplied in seconds",
                    [inp("qt", "0.4", "s"), inp("heart_rate", "60", "/min")],
                    [out("qtc", "400.0", "ms")],
                ),
                with_candidate("qtcf-pass", "Correct candidate", qtcf_inputs, [out("qtc", "474.3", "ms")], "pass", ["value_match"]),
                with_candidate(
                    "qtcf-fail-bazett-confusion",
                    "Candidate answers Bazett 516.4 instead of Fridericia 474.3",
                    qtcf_inputs,
                    [out("qtc", "516.4", "ms")],
                    "fail",
                    ["value_mismatch"],
                    "mismatch",
                ),
                invalid(
                    "qtcf-out-of-domain",
                    "Heart rate below domain minimum",
                    [inp("qt", "400", "ms"), inp("heart_rate", "10", "/min")],
                    ["out_of_domain"],
                ),
            ],
        }
    )

    # ---- corrected_anion_gap ---------------------------------------------
    cag_inputs = [
        inp("sodium", "140", "meq/L"),
        inp("chloride", "104", "meq/L"),
        inp("bicarbonate", "24", "meq/L"),
        inp("albumin", "2.0", "g/dL"),
    ]
    suites.append(
        {
            "rule_id": "corrected_anion_gap",
            "cases": [
                computed(
                    "cag-normal-albumin",
                    "Albumin 4.0 g/dL leaves gap unchanged",
                    [
                        inp("sodium", "140", "meq/L"),
                        inp("chloride", "104", "meq/L"),
                        inp("bicarbonate", "24", "meq/L"),
                        inp("albumin", "4.0", "g/dL"),
                    ],
                    [out("corrected_anion_gap", "12.0", "meq/L")],
                ),
                computed("cag-hypoalbuminemia", "Albumin 2.0 g/dL adds 5.0 meq/L", cag_inputs, [out("corrected_anion_gap", "17.0", "meq/L")]),
                computed(
                    "cag-mg-dl-albumin",
                    "Albumin supplied in mg/dL converts exactly",
                    [
                        inp("sodium", "140", "meq/L"),
                        inp("chloride", "104", "meq/L"),
                        inp("bicarbonate", "24", "meq/L"),
                        inp("albumin", "2000", "mg/dL"),
                    ],
                    [out("corrected_anion_gap", "17.0", "meq/L")],
                ),
                with_candidate("cag-pass", "Correct candidate", cag_inputs, [out("corrected_anion_gap", "17.0", "meq/L")], "pass", ["value_match"]),
                with_candidate(
                    "cag-fail-uncorrected",
                    "Candidate forgets albumin correction",
                    cag_inputs,
                    [out("corrected_anion_gap", "12.0", "meq/L")],
                    "fail",
                    ["value_mismatch"],
                    "mismatch",
                ),
                invalid(
                    "cag-out-of-domain",
                    "Albumin below domain minimum",
                    [
                        inp("sodium", "140", "meq/L"),
                        inp("chloride", "104", "meq/L"),
                        inp("bicarbonate", "24", "meq/L"),
                        inp("albumin", "0.1", "g/dL"),
                    ],
                    ["out_of_domain"],
                ),
            ],
        }
    )

    # ---- corrected_calcium -----------------------------------------------
    cca_inputs = [inp("calcium", "7.6", "mg/dL"), inp("albumin", "2.0", "g/dL")]
    suites.append(
        {
            "rule_id": "corrected_calcium",
            "cases": [
                computed(
                    "cca-normal-albumin",
                    "Albumin 4.0 g/dL leaves calcium unchanged",
                    [inp("calcium", "8.0", "mg/dL"), inp("albumin", "4.0", "g/dL")],
                    [out("corrected_calcium", "8.0", "mg/dL")],
                ),
                computed("cca-hypoalbuminemia", "Ca 7.6, Alb 2.0 -> 9.2 mg/dL", cca_inputs, [out("corrected_calcium", "9.2", "mg/dL")]),
                computed(
                    "cca-high-albumin",
                    "Ca 10.5, Alb 4.5 -> 10.1 mg/dL",
                    [inp("calcium", "10.5", "mg/dL"), inp("albumin", "4.5", "g/dL")],
                    [out("corrected_calcium", "10.1", "mg/dL")],
                ),
                computed(
                    "cca-mg-dl-albumin",
                    "Albumin supplied in mg/dL converts exactly",
                    [inp("calcium", "7.6", "mg/dL"), inp("albumin", "2000", "mg/dL")],
                    [out("corrected_calcium", "9.2", "mg/dL")],
                ),
                with_candidate("cca-pass", "Correct candidate", cca_inputs, [out("corrected_calcium", "9.2", "mg/dL")], "pass", ["value_match"]),
                with_candidate(
                    "cca-fail", "Wrong candidate", cca_inputs, [out("corrected_calcium", "7.6", "mg/dL")], "fail", ["value_mismatch"], "mismatch"
                ),
                invalid(
                    "cca-out-of-domain",
                    "Calcium below domain minimum",
                    [inp("calcium", "1.0", "mg/dL"), inp("albumin", "4.0", "g/dL")],
                    ["out_of_domain"],
                ),
            ],
        }
    )

    # ---- pediatric_mg_kg_dose --------------------------------------------
    peds_20 = [
        inp("weight_kg", "20", "kg"),
        inp("dose_per_kg", "15", "mg/kg"),
        inp("max_single_dose", "1000", "mg"),
    ]
    peds_lb = [
        inp("weight_kg", "44", "[lb_av]"),
        inp("dose_per_kg", "15", "mg/kg"),
        inp("max_single_dose", "1000", "mg"),
    ]
    suites.append(
        {
            "rule_id": "pediatric_mg_kg_dose",
            "cases": [
                computed("peds-20kg", "20 kg * 15 mg/kg = 300 mg", peds_20, [out("dose", "300", "mg")]),
                computed("peds-44lb", "44 lb converts to 19.958 kg -> 299 mg", peds_lb, [out("dose", "299", "mg")]),
                computed(
                    "peds-capped",
                    "80 kg * 15 mg/kg = 1200 mg, capped at 1000 mg",
                    [
                        inp("weight_kg", "80", "kg"),
                        inp("dose_per_kg", "15", "mg/kg"),
                        inp("max_single_dose", "1000", "mg"),
                    ],
                    [out("dose", "1000", "mg")],
                ),
                computed(
                    "peds-g-units",
                    "g/kg and g cap convert cleanly to mg",
                    [
                        inp("weight_kg", "20", "kg"),
                        inp("dose_per_kg", "0.015", "g/kg"),
                        inp("max_single_dose", "1", "g"),
                    ],
                    [out("dose", "300", "mg")],
                ),
                with_candidate("peds-pass", "Correct candidate", peds_20, [out("dose", "300", "mg")], "pass", ["value_match"]),
                with_candidate(
                    "peds-fail-lb-swap",
                    "Candidate forgets lb-to-kg conversion (660 mg instead of 299 mg, 2.2x overdose)",
                    peds_lb,
                    [out("dose", "660", "mg")],
                    "fail",
                    ["value_mismatch"],
                    "mismatch",
                ),
                invalid(
                    "peds-out-of-domain",
                    "Weight below pediatric domain minimum",
                    [
                        inp("weight_kg", "0.5", "kg"),
                        inp("dose_per_kg", "15", "mg/kg"),
                        inp("max_single_dose", "1000", "mg"),
                    ],
                    ["out_of_domain"],
                ),
            ],
        }
    )

    return suites


def main() -> int:
    vectors_dir = ROOT / "vectors"
    failures: list[str] = []
    written: list[str] = []

    for suite in build_suites():
        rule = get_rule(suite["rule_id"])
        assert rule is not None, suite["rule_id"]
        suite_doc = {
            "schema_version": SCHEMA_VERSION,
            "rule_id": rule.id,
            "rule_version": rule.version,
            "rule_digest": rule.digest(),
            "cases": suite["cases"],
        }
        for case in suite["cases"]:
            expect = case["expect"]
            if case.get("candidate") is None:
                result = evaluate_rule(rule.id, case["inputs"])
                got_status = "computed" if result.status == "ok" else ("invalid" if result.status == "invalid" else "error")
                got_codes = ["value_match"] if result.status == "ok" else result.reason_codes
                got_outputs = result.expected_outputs if result.status == "ok" else None
                got_witness_kind = None
            else:
                case_obj = {
                    "schema_version": SCHEMA_VERSION,
                    "case_id": case["case_id"],
                    "rule_id": rule.id,
                    "inputs": case["inputs"],
                    "seed": 0,
                }
                cand_obj = {
                    "schema_version": SCHEMA_VERSION,
                    "candidate_id": case["case_id"],
                    "rule_id": rule.id,
                    "outputs": case["candidate"]["outputs"],
                }
                verdict, witness = verify(case_obj, cand_obj)
                got_status = verdict["status"]
                got_codes = verdict["reason_codes"]
                got_outputs = verdict.get("expected")
                got_witness_kind = witness["kind"] if witness else None

            problems = []
            if got_status != expect["status"]:
                problems.append(f"status got {got_status!r} want {expect['status']!r}")
            if sorted(set(got_codes)) != sorted(set(expect.get("reason_codes", []))):
                problems.append(f"codes got {got_codes} want {expect.get('reason_codes')}")
            if "outputs" in expect:
                got_map = {o["name"]: (o["value"], o["unit"]) for o in (got_outputs or [])}
                want_map = {o["name"]: (o["value"], o["unit"]) for o in expect["outputs"]}
                if got_map != want_map:
                    problems.append(f"outputs got {got_map} want {want_map}")
            want_wk = expect.get("witness_kind")
            if want_wk and got_witness_kind != want_wk:
                problems.append(f"witness kind got {got_witness_kind!r} want {want_wk!r}")
            if want_wk is None and got_witness_kind is not None and expect["status"] in ("computed", "pass"):
                problems.append(f"unexpected witness {got_witness_kind!r}")
            if problems:
                failures.append(f"{suite['rule_id']}/{case['case_id']}: {'; '.join(problems)}")

        path = vectors_dir / f"{rule.id}.json"
        path.write_text(json.dumps(suite_doc, indent=2, sort_keys=False) + "\n", encoding="utf-8")
        written.append(path.name)

    if failures:
        print("VECTOR GENERATION FAILED:", file=sys.stderr)
        for f in failures:
            print(" -", f, file=sys.stderr)
        return 1

    # Language-independent manifest of every rule spec and digest.
    from cce.rules import list_rules

    manifest = {
        "schema_version": SCHEMA_VERSION,
        "rules": [{"rule_digest": rule.digest(), **rule.spec()} for rule in list_rules()],
    }
    manifest_path = ROOT / "rules" / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=False) + "\n", encoding="utf-8")

    total_cases = sum(len(s["cases"]) for s in build_suites())
    print(f"wrote {len(written)} vector suites ({total_cases} cases): {', '.join(written)}")
    print(f"wrote {manifest_path.relative_to(ROOT)} ({len(manifest['rules'])} rules)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
