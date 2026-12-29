"""The CCE v0 reference rule core.

Every rule declares its inputs (with UCUM units and inclusive domain bounds),
its outputs (unit, decimal places, rounding mode), its citation, its exact
parameters, and its rounding policy. Rule digests are computed from this
declarative specification, never from Python source text, so other languages
can reproduce the same digest from the published spec and vectors.

Clinical note: these rules are a technical demonstration of the evidence
format. They are not medical advice and have not been reviewed or cleared for
clinical use.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Callable

from .canonical import digest_obj
from .mathx import cbrt, power, sqrt

D = Decimal
ZERO = D(0)
ONE = D(1)


@dataclass(frozen=True)
class Citation:
    title: str
    authors: str
    source: str
    year: int | str
    doi: str | None = None
    url: str | None = None
    note: str | None = None

    def as_dict(self) -> dict:
        out: dict = {
            "title": self.title,
            "authors": self.authors,
            "source": self.source,
            "year": self.year,
        }
        if self.doi:
            out["doi"] = self.doi
        if self.url:
            out["url"] = self.url
        if self.note:
            out["note"] = self.note
        return out


@dataclass(frozen=True)
class InputSpec:
    name: str
    kind: str  # "decimal" | "bool" | "enum"
    description: str
    unit: str | None = None
    minimum: Decimal | None = None
    maximum: Decimal | None = None
    quantum: Decimal | None = None
    choices: tuple[str, ...] = ()

    def as_dict(self) -> dict:
        out: dict = {"name": self.name, "kind": self.kind, "description": self.description}
        if self.unit is not None:
            out["unit"] = self.unit
        if self.minimum is not None:
            out["minimum"] = str(self.minimum)
        if self.maximum is not None:
            out["maximum"] = str(self.maximum)
        if self.quantum is not None:
            out["quantum"] = str(self.quantum)
        if self.choices:
            out["choices"] = list(self.choices)
        return out


@dataclass(frozen=True)
class OutputSpec:
    name: str
    unit: str
    places: int
    rounding: str
    description: str

    def as_dict(self) -> dict:
        return {
            "name": self.name,
            "unit": self.unit,
            "places": self.places,
            "rounding": self.rounding,
            "description": self.description,
        }


@dataclass
class RuleResult:
    outputs: dict[str, Decimal]
    steps: list[dict]


# An invariant receives (canonical inputs, raw outputs, evaluate-perturbed).
InvariantFn = Callable[[dict, dict, Callable[[dict], dict]], bool]


@dataclass(frozen=True)
class Invariant:
    id: str
    description: str
    check: InvariantFn


@dataclass(frozen=True)
class Rule:
    id: str
    version: str
    title: str
    formula: str
    citation: Citation
    rounding_policy: str
    inputs: tuple[InputSpec, ...]
    outputs: tuple[OutputSpec, ...]
    compute: Callable[[dict], RuleResult]
    invariants: tuple[Invariant, ...] = ()
    parameters: dict[str, str] = field(default_factory=dict)
    validate: Callable[[dict], list[tuple[str, str]]] | None = None

    def spec(self) -> dict:
        return {
            "rule_id": self.id,
            "rule_version": self.version,
            "title": self.title,
            "formula": self.formula,
            "citation": self.citation.as_dict(),
            "parameters": dict(self.parameters),
            "rounding_policy": self.rounding_policy,
            "inputs": [i.as_dict() for i in self.inputs],
            "outputs": [o.as_dict() for o in self.outputs],
        }

    def digest(self) -> str:
        return digest_obj(self.spec())


def _step(label: str, expression: str, value: Decimal, unit: str | None = None) -> dict:
    out = {"label": label, "expression": expression, "value": str(value)}
    if unit is not None:
        out["unit"] = unit
    return out


def _with(values: dict, **changes) -> dict:
    out = dict(values)
    out.update(changes)
    return out


# ---------------------------------------------------------------------------
# Rules
# ---------------------------------------------------------------------------

_BMI = Rule(
    id="bmi",
    version="1.0.0",
    title="Body Mass Index (BMI)",
    formula="weight_kg / (height_cm / 100)^2",
    citation=Citation(
        title="Body mass index (BMI)",
        authors="World Health Organization",
        source="WHO",
        year=2024,
        url="https://www.who.int/data/gho/data/indicators/indicator-details/GHO/body-mass-index-(bmi)",
    ),
    rounding_policy="House policy: round-half-even to 1 decimal place; WHO does not specify a rounding rule.",
    inputs=(
        InputSpec("weight_kg", "decimal", "Body weight", unit="kg", minimum=D("1"), maximum=D("500"), quantum=D("0.1")),
        InputSpec("height_cm", "decimal", "Height", unit="cm", minimum=D("30"), maximum=D("300"), quantum=D("0.1")),
    ),
    outputs=(OutputSpec("bmi", "kg/m2", 1, "half_even", "Body mass index"),),
    parameters={"height_divisor": "100"},
    compute=lambda v: _bmi_compute(v),
    invariants=(
        Invariant("bmi_positive", "BMI is positive", lambda v, o, ev: o["bmi"] > ZERO),
        Invariant(
            "bmi_increases_with_weight",
            "Increasing weight at fixed height does not decrease BMI",
            lambda v, o, ev: ev(_with(v, weight_kg=v["weight_kg"] + D("10")))["bmi"] >= o["bmi"]
            if v["weight_kg"] + D("10") <= D("500")
            else True,
        ),
        Invariant(
            "bmi_decreases_with_height",
            "Increasing height at fixed weight does not increase BMI",
            lambda v, o, ev: ev(_with(v, height_cm=v["height_cm"] + D("10")))["bmi"] <= o["bmi"]
            if v["height_cm"] + D("10") <= D("300")
            else True,
        ),
    ),
)


def _bmi_compute(v: dict) -> RuleResult:
    height_m = v["height_cm"] / D("100")
    bmi = v["weight_kg"] / (height_m * height_m)
    return RuleResult(
        outputs={"bmi": bmi},
        steps=[
            _step("height_m", "height_cm / 100", height_m, "m"),
            _step("bmi", "weight_kg / height_m^2", bmi, "kg/m2"),
        ],
    )


_BSA = Rule(
    id="bsa_mosteller",
    version="1.0.0",
    title="Body Surface Area (Mosteller)",
    formula="sqrt(height_cm * weight_kg / 3600)",
    citation=Citation(
        title="Simplified calculation of body-surface area",
        authors="Mosteller RD",
        source="New England Journal of Medicine 1987;317(17):1098",
        year=1987,
        doi="10.1056/NEJM198710223171717",
    ),
    rounding_policy="House policy: round-half-even to 2 decimal places; the source does not specify rounding.",
    inputs=(
        InputSpec("height_cm", "decimal", "Height", unit="cm", minimum=D("30"), maximum=D("300"), quantum=D("0.1")),
        InputSpec("weight_kg", "decimal", "Body weight", unit="kg", minimum=D("1"), maximum=D("500"), quantum=D("0.1")),
    ),
    outputs=(OutputSpec("bsa", "m2", 2, "half_even", "Body surface area"),),
    parameters={"divisor": "3600"},
    compute=lambda v: _bsa_compute(v),
    invariants=(
        Invariant("bsa_positive", "BSA is positive", lambda v, o, ev: o["bsa"] > ZERO),
        Invariant(
            "bsa_increases_with_weight",
            "Increasing weight does not decrease BSA",
            lambda v, o, ev: ev(_with(v, weight_kg=v["weight_kg"] + D("10")))["bsa"] >= o["bsa"]
            if v["weight_kg"] + D("10") <= D("500")
            else True,
        ),
        Invariant(
            "bsa_increases_with_height",
            "Increasing height does not decrease BSA",
            lambda v, o, ev: ev(_with(v, height_cm=v["height_cm"] + D("10")))["bsa"] >= o["bsa"]
            if v["height_cm"] + D("10") <= D("300")
            else True,
        ),
    ),
)


def _bsa_compute(v: dict) -> RuleResult:
    bsa = sqrt(v["height_cm"] * v["weight_kg"] / D("3600"))
    return RuleResult(
        outputs={"bsa": bsa},
        steps=[_step("bsa", "sqrt(height_cm * weight_kg / 3600)", bsa, "m2")],
    )


_COCKCROFT = Rule(
    id="cockcroft_gault",
    version="1.0.0",
    title="Creatinine Clearance (Cockcroft-Gault)",
    formula="((140 - age_years) * weight_kg) / (72 * serum_creatinine_mg_dL) * (0.85 if female else 1)",
    citation=Citation(
        title="Prediction of creatinine clearance from serum creatinine",
        authors="Cockcroft DW, Gault MH",
        source="Nephron 1976;16(1):31-41",
        year=1976,
        doi="10.1159/000180580",
    ),
    rounding_policy="House policy: round-half-even to 1 decimal place; the source does not specify rounding.",
    inputs=(
        InputSpec("age_years", "decimal", "Age in years", unit="a", minimum=D("18"), maximum=D("120"), quantum=D("1")),
        InputSpec("weight_kg", "decimal", "Body weight", unit="kg", minimum=D("1"), maximum=D("500"), quantum=D("0.1")),
        InputSpec(
            "serum_creatinine",
            "decimal",
            "Serum creatinine",
            unit="mg/dL",
            minimum=D("0.1"),
            maximum=D("20"),
            quantum=D("0.01"),
        ),
        InputSpec("sex", "enum", "Sex used by the equation", choices=("male", "female")),
    ),
    outputs=(OutputSpec("crcl", "mL/min", 1, "half_even", "Estimated creatinine clearance"),),
    parameters={"age_constant": "140", "divisor": "72", "female_factor": "0.85"},
    compute=lambda v: _cockcroft_compute(v),
    invariants=(
        Invariant("cockcroft_positive", "Creatinine clearance is positive", lambda v, o, ev: o["crcl"] > ZERO),
        Invariant(
            "cockcroft_female_lte_male",
            "The female factor does not increase creatinine clearance",
            lambda v, o, ev: ev(_with(v, sex="female"))["crcl"] <= ev(_with(v, sex="male"))["crcl"],
        ),
        Invariant(
            "cockcroft_decreases_with_age",
            "Increasing age does not increase creatinine clearance",
            lambda v, o, ev: ev(_with(v, age_years=v["age_years"] + D("10")))["crcl"] <= o["crcl"]
            if v["age_years"] + D("10") <= D("120")
            else True,
        ),
        Invariant(
            "cockcroft_decreases_with_creatinine",
            "Increasing serum creatinine does not increase creatinine clearance",
            lambda v, o, ev: ev(_with(v, serum_creatinine=v["serum_creatinine"] + D("0.5")))["crcl"] <= o["crcl"]
            if v["serum_creatinine"] + D("0.5") <= D("20")
            else True,
        ),
    ),
)


def _cockcroft_compute(v: dict) -> RuleResult:
    sex_factor = D("0.85") if v["sex"] == "female" else ONE
    numerator = (D("140") - v["age_years"]) * v["weight_kg"]
    crcl = numerator / (D("72") * v["serum_creatinine"]) * sex_factor
    return RuleResult(
        outputs={"crcl": crcl},
        steps=[
            _step("sex_factor", "0.85 if female else 1", sex_factor),
            _step("crcl", "((140 - age) * weight) / (72 * SCr) * sex_factor", crcl, "mL/min"),
        ],
    )


_EGFR = Rule(
    id="egfr_ckd_epi_2021",
    version="1.0.0",
    title="eGFR (CKD-EPI 2021 creatinine, race-free)",
    formula=(
        "142 * min(Scr/kappa, 1)^alpha * max(Scr/kappa, 1)^-1.200 * 0.9938^age * (1.012 if female else 1); "
        "kappa = 0.7 female / 0.9 male; alpha = -0.241 female / -0.302 male"
    ),
    citation=Citation(
        title="New Creatinine- and Cystatin C-Based Equations to Estimate GFR without Race",
        authors="Inker LA, Eneanya ND, Coresh J, et al.",
        source="New England Journal of Medicine 2021;385(19):1737-1749",
        year=2021,
        doi="10.1056/NEJMoa2102953",
    ),
    rounding_policy=(
        "House policy: round-half-even to 1 decimal place after a single final rounding; "
        "transcendental terms are evaluated at 50 significant digits. The source does not specify rounding."
    ),
    inputs=(
        InputSpec("age_years", "decimal", "Age in years", unit="a", minimum=D("18"), maximum=D("120"), quantum=D("1")),
        InputSpec(
            "serum_creatinine",
            "decimal",
            "Serum creatinine",
            unit="mg/dL",
            minimum=D("0.1"),
            maximum=D("20"),
            quantum=D("0.01"),
        ),
        InputSpec("sex", "enum", "Sex used by the equation", choices=("male", "female")),
    ),
    outputs=(OutputSpec("egfr", "mL/min/{1.73_m2}", 1, "half_even", "Estimated glomerular filtration rate"),),
    parameters={
        "coefficient": "142",
        "kappa_male": "0.9",
        "kappa_female": "0.7",
        "alpha_male": "-0.302",
        "alpha_female": "-0.241",
        "max_exponent": "-1.2",
        "age_base": "0.9938",
        "female_factor": "1.012",
    },
    compute=lambda v: _egfr_compute(v),
    invariants=(
        Invariant("egfr_positive", "eGFR is positive", lambda v, o, ev: o["egfr"] > ZERO),
        Invariant(
            "egfr_decreases_with_creatinine",
            "Increasing serum creatinine does not increase eGFR",
            lambda v, o, ev: ev(_with(v, serum_creatinine=v["serum_creatinine"] + D("0.5")))["egfr"] <= o["egfr"]
            if v["serum_creatinine"] + D("0.5") <= D("20")
            else True,
        ),
    ),
)


def _egfr_compute(v: dict) -> RuleResult:
    female = v["sex"] == "female"
    kappa = D("0.7") if female else D("0.9")
    alpha = D("-0.241") if female else D("-0.302")
    sex_factor = D("1.012") if female else ONE
    ratio = v["serum_creatinine"] / kappa
    low = ratio if ratio < ONE else ONE
    high = ratio if ratio > ONE else ONE
    egfr = (
        D("142")
        * power(low, alpha)
        * power(high, D("-1.2"))
        * power(D("0.9938"), v["age_years"])
        * sex_factor
    )
    return RuleResult(
        outputs={"egfr": egfr},
        steps=[
            _step("scr_over_kappa", "serum_creatinine / kappa", ratio),
            _step("egfr", "142 * min(r,1)^alpha * max(r,1)^-1.200 * 0.9938^age * sex_factor", egfr, "mL/min/{1.73_m2}"),
        ],
    )


_IBW = Rule(
    id="ideal_body_weight_devine",
    version="1.0.0",
    title="Ideal Body Weight (Devine)",
    formula="(50 if male else 45.5) + 2.3 * (height_in - 60)",
    citation=Citation(
        title="Gentamicin therapy",
        authors="Devine BJ",
        source="Drug Intelligence and Clinical Pharmacy 1974;8:650-655",
        year=1974,
        note="Formula commonly cited as the Devine ideal body weight equation.",
    ),
    rounding_policy="House policy: round-half-even to 1 decimal place; the source does not specify rounding.",
    inputs=(
        InputSpec(
            "height_in",
            "decimal",
            "Height in inches",
            unit="[in_i]",
            minimum=D("60"),
            maximum=D("100"),
            quantum=D("0.1"),
        ),
        InputSpec("sex", "enum", "Sex used by the equation", choices=("male", "female")),
    ),
    outputs=(OutputSpec("ibw", "kg", 1, "half_even", "Ideal body weight"),),
    parameters={"male_base_kg": "50", "female_base_kg": "45.5", "per_inch_kg": "2.3", "reference_inches": "60"},
    compute=lambda v: _ibw_compute(v),
    invariants=(
        Invariant("ibw_positive", "Ideal body weight is positive", lambda v, o, ev: o["ibw"] > ZERO),
        Invariant(
            "ibw_male_gt_female",
            "The male base exceeds the female base",
            lambda v, o, ev: ev(_with(v, sex="male"))["ibw"] > ev(_with(v, sex="female"))["ibw"],
        ),
        Invariant(
            "ibw_increases_with_height",
            "Increasing height does not decrease ideal body weight",
            lambda v, o, ev: ev(_with(v, height_in=v["height_in"] + D("5")))["ibw"] >= o["ibw"]
            if v["height_in"] + D("5") <= D("100")
            else True,
        ),
    ),
)


def _ibw_compute(v: dict) -> RuleResult:
    base = D("50") if v["sex"] == "male" else D("45.5")
    ibw = base + D("2.3") * (v["height_in"] - D("60"))
    return RuleResult(
        outputs={"ibw": ibw},
        steps=[_step("ibw", "(50 or 45.5) + 2.3 * (height_in - 60)", ibw, "kg")],
    )


_ANION_GAP = Rule(
    id="anion_gap",
    version="1.0.0",
    title="Serum Anion Gap",
    formula="sodium - (chloride + bicarbonate)",
    citation=Citation(
        title="Clinical use of the anion gap",
        authors="Emmett M, Narins RG",
        source="Medicine (Baltimore) 1977;56(1):38-54",
        year=1977,
        doi="10.1097/00005792-197701000-00002",
    ),
    rounding_policy="House policy: round-half-even to 1 decimal place; the source does not specify rounding.",
    inputs=(
        InputSpec("sodium", "decimal", "Serum sodium", unit="meq/L", minimum=D("100"), maximum=D("180"), quantum=D("1")),
        InputSpec("chloride", "decimal", "Serum chloride", unit="meq/L", minimum=D("70"), maximum=D("130"), quantum=D("1")),
        InputSpec("bicarbonate", "decimal", "Serum bicarbonate", unit="meq/L", minimum=D("5"), maximum=D("40"), quantum=D("1")),
    ),
    outputs=(OutputSpec("anion_gap", "meq/L", 1, "half_even", "Serum anion gap"),),
    parameters={},
    compute=lambda v: _anion_gap_compute(v),
    invariants=(
        Invariant(
            "anion_gap_decreases_with_chloride",
            "Increasing chloride does not increase the anion gap",
            lambda v, o, ev: ev(_with(v, chloride=v["chloride"] + D("5")))["anion_gap"] <= o["anion_gap"]
            if v["chloride"] + D("5") <= D("130")
            else True,
        ),
        Invariant(
            "anion_gap_decreases_with_bicarbonate",
            "Increasing bicarbonate does not increase the anion gap",
            lambda v, o, ev: ev(_with(v, bicarbonate=v["bicarbonate"] + D("5")))["anion_gap"] <= o["anion_gap"]
            if v["bicarbonate"] + D("5") <= D("40")
            else True,
        ),
    ),
)


def _anion_gap_compute(v: dict) -> RuleResult:
    gap = v["sodium"] - (v["chloride"] + v["bicarbonate"])
    return RuleResult(
        outputs={"anion_gap": gap},
        steps=[_step("anion_gap", "sodium - (chloride + bicarbonate)", gap, "meq/L")],
    )


_PF_RATIO = Rule(
    id="pao2_fio2_ratio",
    version="1.0.0",
    title="PaO2/FiO2 Ratio",
    formula="pao2_mmHg / fio2_fraction",
    citation=Citation(
        title="Acute Respiratory Distress Syndrome: The Berlin Definition",
        authors="ARDS Definition Task Force; Ranieri VM, Rubenfeld GD, Thompson BT, et al.",
        source="JAMA 2012;307(23):2526-2533",
        year=2012,
        doi="10.1001/jama.2012.5669",
    ),
    rounding_policy="House policy: round-half-even to 0 decimal places; the source does not specify rounding.",
    inputs=(
        InputSpec("pao2", "decimal", "Arterial oxygen partial pressure", unit="mm[Hg]", minimum=D("20"), maximum=D("700"), quantum=D("1")),
        InputSpec("fio2", "decimal", "Fraction of inspired oxygen (0.21-1.0)", unit="1", minimum=D("0.21"), maximum=D("1"), quantum=D("0.01")),
    ),
    outputs=(OutputSpec("pf_ratio", "mm[Hg]", 0, "half_even", "PaO2/FiO2 ratio"),),
    parameters={},
    compute=lambda v: _pf_compute(v),
    invariants=(
        Invariant("pf_positive", "The P/F ratio is positive", lambda v, o, ev: o["pf_ratio"] > ZERO),
        Invariant(
            "pf_increases_with_pao2",
            "Increasing PaO2 does not decrease the P/F ratio",
            lambda v, o, ev: ev(_with(v, pao2=v["pao2"] + D("50")))["pf_ratio"] >= o["pf_ratio"]
            if v["pao2"] + D("50") <= D("700")
            else True,
        ),
        Invariant(
            "pf_decreases_with_fio2",
            "Increasing FiO2 does not increase the P/F ratio",
            lambda v, o, ev: ev(_with(v, fio2=v["fio2"] + D("0.05")))["pf_ratio"] <= o["pf_ratio"]
            if v["fio2"] + D("0.05") <= D("1")
            else True,
        ),
    ),
)


def _pf_compute(v: dict) -> RuleResult:
    ratio = v["pao2"] / v["fio2"]
    return RuleResult(
        outputs={"pf_ratio": ratio},
        steps=[_step("pf_ratio", "pao2 / fio2", ratio, "mm[Hg]")],
    )


_QTC = Rule(
    id="qtc_bazett",
    version="1.0.0",
    title="QTc (Bazett)",
    formula="qt_ms / sqrt(60 / heart_rate_per_min)",
    citation=Citation(
        title="An analysis of the time-relations of electrocardiograms",
        authors="Bazett HC",
        source="Heart 1920;7:353-370",
        year=1920,
        note="Bazett overcorrects at high heart rates and undercorrects at low heart rates; review before clinical use.",
    ),
    rounding_policy=(
        "House policy: round-half-even to 1 decimal place after a single final rounding; "
        "the square root is evaluated at 50 significant digits. The source does not specify rounding."
    ),
    inputs=(
        InputSpec("qt", "decimal", "QT interval", unit="ms", minimum=D("200"), maximum=D("700"), quantum=D("1")),
        InputSpec("heart_rate", "decimal", "Heart rate", unit="/min", minimum=D("20"), maximum=D("250"), quantum=D("1")),
    ),
    outputs=(OutputSpec("qtc", "ms", 1, "half_even", "Corrected QT interval (Bazett)"),),
    parameters={"seconds_per_minute": "60"},
    compute=lambda v: _qtc_compute(v),
    invariants=(
        Invariant("qtc_positive", "QTc is positive", lambda v, o, ev: o["qtc"] > ZERO),
        Invariant(
            "qtc_increases_with_qt",
            "Increasing QT does not decrease QTc",
            lambda v, o, ev: ev(_with(v, qt=v["qt"] + D("50")))["qtc"] >= o["qtc"] if v["qt"] + D("50") <= D("700") else True,
        ),
        Invariant(
            "qtc_increases_with_heart_rate",
            "Increasing heart rate does not decrease Bazett QTc",
            lambda v, o, ev: ev(_with(v, heart_rate=v["heart_rate"] + D("10")))["qtc"] >= o["qtc"]
            if v["heart_rate"] + D("10") <= D("250")
            else True,
        ),
    ),
)


def _qtc_compute(v: dict) -> RuleResult:
    rr_s = D("60") / v["heart_rate"]
    qtc = v["qt"] / sqrt(rr_s)
    return RuleResult(
        outputs={"qtc": qtc},
        steps=[
            _step("rr_s", "60 / heart_rate", rr_s, "s"),
            _step("qtc", "qt / sqrt(rr_s)", qtc, "ms"),
        ],
    )


_MAP = Rule(
    id="mean_arterial_pressure",
    version="1.0.0",
    title="Mean Arterial Pressure (MAP)",
    formula="dbp + (sbp - dbp) / 3",
    citation=Citation(
        title="Physiology, Mean Arterial Pressure",
        authors="DeMers D, Wachs D",
        source="StatPearls [Internet]. Treasure Island (FL): StatPearls Publishing",
        year=2023,
        url="https://www.ncbi.nlm.nih.gov/books/NBK538226/",
    ),
    rounding_policy="House policy: round-half-even to 1 decimal place; the source does not specify rounding.",
    inputs=(
        InputSpec("sbp", "decimal", "Systolic blood pressure", unit="mm[Hg]", minimum=D("60"), maximum=D("260"), quantum=D("1")),
        InputSpec("dbp", "decimal", "Diastolic blood pressure", unit="mm[Hg]", minimum=D("30"), maximum=D("160"), quantum=D("1")),
    ),
    outputs=(OutputSpec("map", "mm[Hg]", 1, "half_even", "Mean arterial pressure"),),
    parameters={"divisor": "3"},
    compute=lambda v: _map_compute(v),
    invariants=(
        Invariant("map_positive", "MAP is positive", lambda v, o, ev: o["map"] > ZERO),
        Invariant(
            "map_increases_with_sbp",
            "Increasing systolic pressure does not decrease MAP",
            lambda v, o, ev: ev(_with(v, sbp=v["sbp"] + D("10")))["map"] >= o["map"] if v["sbp"] + D("10") <= D("260") else True,
        ),
        Invariant(
            "map_increases_with_dbp",
            "Increasing diastolic pressure does not decrease MAP",
            lambda v, o, ev: ev(_with(v, dbp=v["dbp"] + D("5")))["map"] >= o["map"]
            if v["dbp"] + D("5") <= D("160") and v["dbp"] + D("5") < v["sbp"]
            else True,
        ),
    ),
    validate=lambda v: [("out_of_domain", "sbp must be greater than dbp")] if v["sbp"] <= v["dbp"] else [],
)


def _map_compute(v: dict) -> RuleResult:
    mp = v["dbp"] + (v["sbp"] - v["dbp"]) / D("3")
    return RuleResult(
        outputs={"map": mp},
        steps=[_step("map", "dbp + (sbp - dbp) / 3", mp, "mm[Hg]")],
    )


_CHA2DS2 = Rule(
    id="cha2ds2_vasc",
    version="1.0.0",
    title="CHA2DS2-VASc Score",
    formula=(
        "CHF 1 + hypertension 1 + age>=75 2 (age 65-74: 1) + diabetes 1 + stroke/TIA/TE 2 + "
        "vascular disease 1 + female sex 1"
    ),
    citation=Citation(
        title=(
            "Refining clinical risk stratification for predicting stroke and thromboembolism in atrial fibrillation "
            "using a novel risk factor-based approach: the euro heart survey on atrial fibrillation"
        ),
        authors="Lip GYH, Nieuwlaat R, Pisters R, Lane DA, Crijns HJGM",
        source="Chest 2010;137(2):263-272",
        year=2010,
        doi="10.1378/chest.09-1584",
    ),
    rounding_policy="Integer score; no rounding.",
    inputs=(
        InputSpec("age_years", "decimal", "Age in years", unit="a", minimum=D("18"), maximum=D("120"), quantum=D("1")),
        InputSpec("sex", "enum", "Sex used by the score", choices=("male", "female")),
        InputSpec("chf", "bool", "Congestive heart failure"),
        InputSpec("hypertension", "bool", "Hypertension"),
        InputSpec("diabetes", "bool", "Diabetes mellitus"),
        InputSpec("stroke_tia_thromboembolism", "bool", "Prior stroke, TIA, or thromboembolism"),
        InputSpec("vascular_disease", "bool", "Vascular disease"),
    ),
    outputs=(OutputSpec("score", "1", 0, "half_even", "CHA2DS2-VASc score"),),
    parameters={"max_score": "9"},
    compute=lambda v: _cha2ds2_compute(v),
    invariants=(
        Invariant("cha2ds2_bounds", "Score is between 0 and 9", lambda v, o, ev: ZERO <= o["score"] <= D("9")),
        Invariant(
            "cha2ds2_female_adds_one",
            "Female sex adds exactly one point at fixed other inputs",
            lambda v, o, ev: ev(_with(v, sex="female"))["score"] - ev(_with(v, sex="male"))["score"] == ONE,
        ),
    ),
)


def _cha2ds2_compute(v: dict) -> RuleResult:
    age = v["age_years"]
    age_points = D("2") if age >= D("75") else (ONE if age >= D("65") else ZERO)
    score = (
        age_points
        + (ONE if v["chf"] else ZERO)
        + (ONE if v["hypertension"] else ZERO)
        + (ONE if v["diabetes"] else ZERO)
        + (D("2") if v["stroke_tia_thromboembolism"] else ZERO)
        + (ONE if v["vascular_disease"] else ZERO)
        + (ONE if v["sex"] == "female" else ZERO)
    )
    return RuleResult(
        outputs={"score": score},
        steps=[_step("score", "sum of CHA2DS2-VASc components", score, "1")],
    )


_WELLS = Rule(
    id="wells_dvt",
    version="1.0.0",
    title="Wells Score for DVT",
    formula="sum of 9 criteria (+1 each) minus 2 if an alternative diagnosis is at least as likely",
    citation=Citation(
        title="Evaluation of D-dimer in the diagnosis of suspected deep-vein thrombosis",
        authors="Wells PS, Anderson DR, Rodger M, et al.",
        source="New England Journal of Medicine 2003;349(13):1227-1235",
        year=2003,
        doi="10.1056/NEJMoa023153",
    ),
    rounding_policy="Integer score; no rounding.",
    inputs=(
        InputSpec("active_cancer", "bool", "Active cancer"),
        InputSpec("paralysis_or_paresis_or_plaster_immobilization", "bool", "Paralysis, paresis, or recent plaster immobilization"),
        InputSpec("bedridden_ge_3_days_or_major_surgery_within_12_weeks", "bool", "Bedridden >=3 days or major surgery within 12 weeks"),
        InputSpec("localized_tenderness_deep_venous_system", "bool", "Localized tenderness along the deep venous system"),
        InputSpec("entire_leg_swollen", "bool", "Entire leg swollen"),
        InputSpec("calf_swelling_gt_3cm", "bool", "Calf swelling >3 cm compared with asymptomatic leg"),
        InputSpec("pitting_edema_confined_to_symptomatic_leg", "bool", "Pitting edema confined to symptomatic leg"),
        InputSpec("collateral_superficial_veins", "bool", "Collateral superficial veins"),
        InputSpec("previously_documented_dvt", "bool", "Previously documented DVT"),
        InputSpec("alternative_diagnosis_at_least_as_likely", "bool", "Alternative diagnosis at least as likely as DVT (-2)"),
    ),
    outputs=(OutputSpec("score", "1", 0, "half_even", "Wells score for DVT"),),
    parameters={"max_score": "9", "min_score": "-2"},
    compute=lambda v: _wells_compute(v),
    invariants=(
        Invariant("wells_bounds", "Score is between -2 and 9", lambda v, o, ev: D("-2") <= o["score"] <= D("9")),
        Invariant(
            "wells_alternative_diagnosis_minus_two",
            "The alternative-diagnosis criterion subtracts exactly two points",
            lambda v, o, ev: ev(_with(v, alternative_diagnosis_at_least_as_likely=False))["score"]
            - ev(_with(v, alternative_diagnosis_at_least_as_likely=True))["score"]
            == D("2"),
        ),
    ),
)


_WELLS_POSITIVE = (
    "active_cancer",
    "paralysis_or_paresis_or_plaster_immobilization",
    "bedridden_ge_3_days_or_major_surgery_within_12_weeks",
    "localized_tenderness_deep_venous_system",
    "entire_leg_swollen",
    "calf_swelling_gt_3cm",
    "pitting_edema_confined_to_symptomatic_leg",
    "collateral_superficial_veins",
    "previously_documented_dvt",
)


def _wells_compute(v: dict) -> RuleResult:
    score = sum((ONE if v[name] else ZERO) for name in _WELLS_POSITIVE)
    if v["alternative_diagnosis_at_least_as_likely"]:
        score -= D("2")
    return RuleResult(
        outputs={"score": score},
        steps=[_step("score", "sum of 9 criteria (+1 each) - 2 if alternative diagnosis", score, "1")],
    )


_VANCO = Rule(
    id="vancomycin_loading_dose",
    version="1.0.1",
    title="Vancomycin Loading Dose (25 mg/kg, max 3000 mg)",
    formula="min(25 * weight_kg, 3000)",
    citation=Citation(
        title=(
            "Therapeutic monitoring of vancomycin for serious methicillin-resistant Staphylococcus aureus infections: "
            "A revised consensus guideline and review by ASHP, IDSA, PIDS, and SIDP"
        ),
        authors="Rybak MJ, Le J, Lodise TP, et al.",
        source="American Journal of Health-System Pharmacy 2020;77(11):835-864",
        year=2020,
        doi="10.1093/ajhp/zxaa036",
    ),
    rounding_policy=(
        "House policy: 25 mg/kg, one point inside the guideline's 20-35 mg/kg range for critically ill adults "
        "(actual body weight, 3000 mg maximum), and round-half-even to 0 decimal places. The guideline suggests "
        "20-25 mg/kg in obesity and does not specify rounding."
    ),
    inputs=(InputSpec("weight_kg", "decimal", "Actual body weight", unit="kg", minimum=D("20"), maximum=D("300"), quantum=D("0.1")),),
    outputs=(OutputSpec("dose", "mg", 0, "half_even", "Loading dose"),),
    parameters={"dose_per_kg_mg": "25", "max_dose_mg": "3000"},
    compute=lambda v: _vanco_compute(v),
    invariants=(
        Invariant("vanco_bounds", "Dose is between 0 and 3000 mg", lambda v, o, ev: ZERO <= o["dose"] <= D("3000")),
        Invariant(
            "vanco_capped_at_max",
            "Dose equals the 3000 mg maximum at weights >= 120 kg",
            lambda v, o, ev: o["dose"] == D("3000") if v["weight_kg"] >= D("120") else True,
        ),
        Invariant(
            "vanco_increases_with_weight",
            "Increasing weight does not decrease the loading dose",
            lambda v, o, ev: ev(_with(v, weight_kg=v["weight_kg"] + D("10")))["dose"] >= o["dose"]
            if v["weight_kg"] + D("10") <= D("300")
            else True,
        ),
    ),
)


def _vanco_compute(v: dict) -> RuleResult:
    uncapped = D("25") * v["weight_kg"]
    dose = uncapped if uncapped < D("3000") else D("3000")
    return RuleResult(
        outputs={"dose": dose},
        steps=[
            _step("uncapped_mg", "25 * weight_kg", uncapped, "mg"),
            _step("dose", "min(uncapped_mg, 3000)", dose, "mg"),
        ],
    )


_QTC_FRIDERICIA = Rule(
    id="qtc_fridericia",
    version="1.0.0",
    title="QTc (Fridericia)",
    formula="qt_ms / (60 / heart_rate_per_min)^(1/3)",
    citation=Citation(
        title="Die Systolendauer im Elektrokardiogramm bei normalen Menschen und bei Herzkranken",
        authors="Fridericia LS",
        source="Acta Medica Scandinavica 1920;53:469-486",
        year=1920,
        doi="10.1111/j.0954-6820.1920.tb18266.x",
    ),
    rounding_policy=(
        "House policy: round-half-even to 1 decimal place after a single final rounding; "
        "the cube root is evaluated at 50 significant digits. The source does not specify rounding."
    ),
    inputs=(
        InputSpec("qt", "decimal", "QT interval", unit="ms", minimum=D("200"), maximum=D("700"), quantum=D("1")),
        InputSpec("heart_rate", "decimal", "Heart rate", unit="/min", minimum=D("20"), maximum=D("250"), quantum=D("1")),
    ),
    outputs=(OutputSpec("qtc", "ms", 1, "half_even", "Corrected QT interval (Fridericia)"),),
    parameters={"seconds_per_minute": "60", "rr_exponent": "1/3"},
    compute=lambda v: _qtc_fridericia_compute(v),
    invariants=(
        Invariant("qtc_f_positive", "Fridericia QTc is positive", lambda v, o, ev: o["qtc"] > ZERO),
        Invariant(
            "qtc_f_increases_with_qt",
            "Increasing QT does not decrease Fridericia QTc",
            lambda v, o, ev: ev(_with(v, qt=v["qt"] + D("50")))["qtc"] >= o["qtc"]
            if v["qt"] + D("50") <= D("700")
            else True,
        ),
        Invariant(
            "qtc_f_increases_with_heart_rate",
            "Increasing heart rate does not decrease Fridericia QTc",
            lambda v, o, ev: ev(_with(v, heart_rate=v["heart_rate"] + D("10")))["qtc"] >= o["qtc"]
            if v["heart_rate"] + D("10") <= D("250")
            else True,
        ),
    ),
)


def _qtc_fridericia_compute(v: dict) -> RuleResult:
    rr_s = D("60") / v["heart_rate"]
    qtc = v["qt"] / cbrt(rr_s)
    return RuleResult(
        outputs={"qtc": qtc},
        steps=[
            _step("rr_s", "60 / heart_rate", rr_s, "s"),
            _step("qtc", "qt / cbrt(rr_s)", qtc, "ms"),
        ],
    )


_CORRECTED_ANION_GAP = Rule(
    id="corrected_anion_gap",
    version="1.0.1",
    title="Albumin-Corrected Anion Gap (Figge)",
    formula="(sodium - (chloride + bicarbonate)) + 2.5 * (4.0 - albumin_g_dL)",
    citation=Citation(
        title="Anion gap and hypoalbuminemia",
        authors="Figge J, Jabor A, Kazda A, Fencl V",
        source="Critical Care Medicine 1998;26(11):1807-1810",
        year=1998,
        doi="10.1097/00003246-199811000-00019",
        note=(
            "The paper gives the 2.5 factor (albumin in g/dL) and leaves the normal albumin to the user. "
            "This rule uses 4.0 g/dL; a 4.4 g/dL reference adds 1.0 meq/L."
        ),
    ),
    rounding_policy="House policy: round-half-even to 1 decimal place; the source does not specify rounding.",
    inputs=(
        InputSpec("sodium", "decimal", "Serum sodium", unit="meq/L", minimum=D("100"), maximum=D("180"), quantum=D("1")),
        InputSpec("chloride", "decimal", "Serum chloride", unit="meq/L", minimum=D("70"), maximum=D("130"), quantum=D("1")),
        InputSpec("bicarbonate", "decimal", "Serum bicarbonate", unit="meq/L", minimum=D("5"), maximum=D("40"), quantum=D("1")),
        InputSpec("albumin", "decimal", "Serum albumin", unit="g/dL", minimum=D("0.5"), maximum=D("6.5"), quantum=D("0.1")),
    ),
    outputs=(OutputSpec("corrected_anion_gap", "meq/L", 1, "half_even", "Albumin-corrected serum anion gap"),),
    parameters={"reference_albumin_g_dL": "4.0", "albumin_slope": "2.5"},
    compute=lambda v: _corrected_ag_compute(v),
    invariants=(
        Invariant(
            "cag_decreases_with_albumin",
            "Increasing albumin does not increase corrected anion gap",
            lambda v, o, ev: ev(_with(v, albumin=v["albumin"] + D("0.5")))["corrected_anion_gap"] <= o["corrected_anion_gap"]
            if v["albumin"] + D("0.5") <= D("6.5")
            else True,
        ),
    ),
)


def _corrected_ag_compute(v: dict) -> RuleResult:
    raw_ag = v["sodium"] - (v["chloride"] + v["bicarbonate"])
    corrected = raw_ag + D("2.5") * (D("4.0") - v["albumin"])
    return RuleResult(
        outputs={"corrected_anion_gap": corrected},
        steps=[
            _step("raw_anion_gap", "sodium - (chloride + bicarbonate)", raw_ag, "meq/L"),
            _step("corrected_anion_gap", "raw_anion_gap + 2.5 * (4.0 - albumin)", corrected, "meq/L"),
        ],
    )


_CORRECTED_CALCIUM = Rule(
    id="corrected_calcium",
    version="1.0.1",
    title="Albumin-Corrected Serum Calcium (0.8 factor)",
    formula="calcium_mg_dL + 0.8 * (4.0 - albumin_g_dL)",
    citation=Citation(
        title=(
            "Approximation of Corrected Calcium Concentrations in Advanced Chronic Kidney Disease Patients "
            "with or without Dialysis Therapy"
        ),
        authors="Kaku Y, Ookawara S, Miyazawa H, et al.",
        source="Nephron Extra 2015;5(2):39-49 (Formula 3, credited there to Portale 1999)",
        year=2015,
        doi="10.1159/000437215",
        note=(
            "Payne et al. 1973 (doi:10.1136/bmj.4.5893.643), often cited for this equation, published a factor "
            "of 1.0: calcium - albumin + 4.0. At albumin 2.0 g/dL the two differ by 0.4 mg/dL."
        ),
    ),
    rounding_policy="House policy: round-half-even to 1 decimal place; the source does not specify rounding.",
    inputs=(
        InputSpec("calcium", "decimal", "Total serum calcium", unit="mg/dL", minimum=D("3.0"), maximum=D("20.0"), quantum=D("0.1")),
        InputSpec("albumin", "decimal", "Serum albumin", unit="g/dL", minimum=D("0.5"), maximum=D("6.5"), quantum=D("0.1")),
    ),
    outputs=(OutputSpec("corrected_calcium", "mg/dL", 1, "half_even", "Albumin-corrected serum calcium"),),
    parameters={"reference_albumin_g_dL": "4.0", "albumin_slope": "0.8"},
    compute=lambda v: _corrected_ca_compute(v),
    invariants=(
        Invariant("cca_positive", "Corrected calcium is positive", lambda v, o, ev: o["corrected_calcium"] > ZERO),
        Invariant(
            "cca_decreases_with_albumin",
            "Increasing albumin does not increase corrected calcium",
            lambda v, o, ev: ev(_with(v, albumin=v["albumin"] + D("0.5")))["corrected_calcium"] <= o["corrected_calcium"]
            if v["albumin"] + D("0.5") <= D("6.5")
            else True,
        ),
    ),
)


def _corrected_ca_compute(v: dict) -> RuleResult:
    corrected = v["calcium"] + D("0.8") * (D("4.0") - v["albumin"])
    return RuleResult(
        outputs={"corrected_calcium": corrected},
        steps=[_step("corrected_calcium", "calcium + 0.8 * (4.0 - albumin)", corrected, "mg/dL")],
    )


_PEDIATRIC_MG_KG_DOSE = Rule(
    id="pediatric_mg_kg_dose",
    version="1.0.1",
    title="Pediatric Weight-Based Single Dose (mg/kg with cap)",
    formula="min(weight_kg * dose_per_kg, max_single_dose_mg)",
    citation=Citation(
        title="Acetaminophen injection prescribing information, section 2.3 and Table 2 (children 2 to 12 years)",
        authors="Mylan Institutional LLC",
        source="DailyMed, US National Library of Medicine, label revised March 2026",
        year=2026,
        url="https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1d456d07-fca2-4d43-92c0-f3b3c8b54420",
        note=(
            "One label that states a dose this way: 15 mg/kg with a maximum single dose of 15 mg/kg, up to 750 mg. "
            "The dose per kilogram and the cap are inputs, so the rule itself is not specific to a drug."
        ),
    ),
    rounding_policy="House policy: round-half-even to 0 decimal places (whole mg) after applying the single-dose cap.",
    inputs=(
        InputSpec("weight_kg", "decimal", "Patient body weight", unit="kg", minimum=D("2.0"), maximum=D("120.0"), quantum=D("0.1")),
        InputSpec("dose_per_kg", "decimal", "Ordered dose per kilogram", unit="mg/kg", minimum=D("0.1"), maximum=D("100.0"), quantum=D("0.1")),
        InputSpec("max_single_dose", "decimal", "Maximum single dose cap", unit="mg", minimum=D("1.0"), maximum=D("4000.0"), quantum=D("1")),
    ),
    outputs=(OutputSpec("dose", "mg", 0, "half_even", "Capped single dose"),),
    parameters={},
    compute=lambda v: _pediatric_dose_compute(v),
    invariants=(
        Invariant("peds_dose_positive", "Dose is positive", lambda v, o, ev: o["dose"] > ZERO),
        Invariant(
            "peds_dose_respects_cap",
            "Dose never exceeds max_single_dose",
            lambda v, o, ev: o["dose"] <= v["max_single_dose"],
        ),
        Invariant(
            "peds_dose_increases_with_weight",
            "Increasing weight does not decrease dose",
            lambda v, o, ev: ev(_with(v, weight_kg=v["weight_kg"] + D("5")))["dose"] >= o["dose"]
            if v["weight_kg"] + D("5") <= D("120.0")
            else True,
        ),
    ),
)


def _pediatric_dose_compute(v: dict) -> RuleResult:
    uncapped = v["weight_kg"] * v["dose_per_kg"]
    cap = v["max_single_dose"]
    dose = uncapped if uncapped < cap else cap
    return RuleResult(
        outputs={"dose": dose},
        steps=[
            _step("uncapped_mg", "weight_kg * dose_per_kg", uncapped, "mg"),
            _step("dose", "min(uncapped_mg, max_single_dose)", dose, "mg"),
        ],
    )


RULES: dict[str, Rule] = {
    r.id: r
    for r in (
        _BMI,
        _BSA,
        _COCKCROFT,
        _EGFR,
        _IBW,
        _ANION_GAP,
        _CORRECTED_ANION_GAP,
        _CORRECTED_CALCIUM,
        _PF_RATIO,
        _QTC,
        _QTC_FRIDERICIA,
        _MAP,
        _CHA2DS2,
        _WELLS,
        _VANCO,
        _PEDIATRIC_MG_KG_DOSE,
    )
}


def get_rule(rule_id: str) -> Rule | None:
    return RULES.get(rule_id)


def list_rules() -> list[Rule]:
    return [RULES[k] for k in sorted(RULES)]
