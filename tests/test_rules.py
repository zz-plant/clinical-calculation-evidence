from decimal import Decimal

from cce.canonical import digest_obj
from cce.rules import get_rule, list_rules
from cce.units import UNITS, known_unit


def test_sixteen_rules_registered():
    rules = list_rules()
    assert len(rules) == 16
    assert {r.id for r in rules} == {
        "bmi",
        "bsa_mosteller",
        "cockcroft_gault",
        "egfr_ckd_epi_2021",
        "ideal_body_weight_devine",
        "anion_gap",
        "corrected_anion_gap",
        "corrected_calcium",
        "pao2_fio2_ratio",
        "qtc_bazett",
        "qtc_fridericia",
        "mean_arterial_pressure",
        "cha2ds2_vasc",
        "wells_dvt",
        "vancomycin_loading_dose",
        "pediatric_mg_kg_dose",
    }


def test_rule_specs_have_citations_units_and_bounds():
    for rule in list_rules():
        spec = rule.spec()
        assert spec["rule_id"] == rule.id
        assert spec["citation"]["title"]
        assert spec["citation"]["source"]
        assert spec["rounding_policy"]
        assert spec["outputs"], rule.id
        for output in spec["outputs"]:
            assert known_unit(output["unit"]), (rule.id, output["unit"])
        for inp in spec["inputs"]:
            if inp["kind"] == "decimal":
                assert inp["unit"] in UNITS, (rule.id, inp["name"], inp.get("unit"))
                assert Decimal(inp["minimum"]) <= Decimal(inp["maximum"])
                assert Decimal(inp["quantum"]) > 0
            elif inp["kind"] == "enum":
                assert inp["choices"]
        assert rule.invariants, rule.id


def test_rule_digest_is_deterministic_and_hex():
    for rule in list_rules():
        d1 = rule.digest()
        d2 = get_rule(rule.id).digest()
        assert d1 == d2
        assert d1.startswith("sha256:")
        assert len(d1) == len("sha256:") + 64
        assert d1 == digest_obj(rule.spec())


def test_manifest_matches_current_rules():
    import json
    from pathlib import Path

    path = Path(__file__).resolve().parent.parent / "rules" / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    assert manifest["schema_version"] == "cce/0.1"
    by_id = {entry["rule_id"]: entry for entry in manifest["rules"]}
    for rule in list_rules():
        assert rule.id in by_id
        entry = by_id[rule.id]
        assert entry["rule_digest"] == rule.digest()
        assert {k: v for k, v in entry.items() if k != "rule_digest"} == rule.spec()


def test_rule_spec_has_no_floats():
    """Digests are taken over exact strings, never binary floats."""
    def walk(value):
        if isinstance(value, dict):
            for v in value.values():
                walk(v)
        elif isinstance(value, list):
            for v in value:
                walk(v)
        else:
            assert not isinstance(value, float)

    for rule in list_rules():
        walk(rule.spec())


def test_corrected_calcium_does_not_credit_payne_for_the_0_8_factor():
    """Payne 1973 published calcium - albumin + 4.0 (factor 1.0), not 0.8."""
    spec = get_rule("corrected_calcium").spec()
    assert spec["parameters"]["albumin_slope"] == "0.8"
    assert spec["citation"]["doi"] != "10.1136/bmj.4.5893.643"
    assert "factor of 1.0" in spec["citation"]["note"]


def test_vancomycin_rule_names_the_guideline_range():
    spec = get_rule("vancomycin_loading_dose").spec()
    assert "20-35 mg/kg" in spec["rounding_policy"]


def test_pediatric_rule_cites_a_source_with_an_address():
    citation = get_rule("pediatric_mg_kg_dose").spec()["citation"]
    assert citation["url"].startswith("https://dailymed.nlm.nih.gov/")
    assert "convention" not in citation["source"]
