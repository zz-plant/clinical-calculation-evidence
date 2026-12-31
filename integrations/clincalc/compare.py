"""Feed a fixed, synthetic overlap set from clincalc into the strict CCE checker."""
import argparse
import csv
from decimal import Decimal
from importlib.metadata import version
import io
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cce.inspect_scorer import score_calculation

# Explicit selection keeps converted units and different formula variants out.
CASES = {
    "bmi": ("bmi", ["bmi-typical", "bmi-tie-20.05", "bmi-tie-20.15", "bmi-domain-min"]),
    "cockcroft_gault": ("cockcroft_gault", ["cg-male", "cg-female", "cg-low-bound"]),
    "egfr_ckd_epi_2021": ("egfr", ["egfr-60m", "egfr-50f", "egfr-70m-scr1.2"]),
    "qtc_bazett": ("qtc", ["qtc-hr60", "qtc-hr100"]),
}
FIELDS = {
    "weight_kg": ("weight_kg", "kg"), "height_cm": ("height_cm", "cm"),
    "age_years": ("age", "a"), "sex": ("sex", None),
    "serum_creatinine": ("creatinine", "mg/dL"),
    "qt": ("qt_ms", "ms"), "heart_rate": ("heart_rate_bpm", "/min"),
}


def arguments(inputs):
    args = {}
    for item in inputs:
        name, unit = FIELDS[item["name"]]
        if item.get("unit") != unit:
            raise ValueError(f"Cannot pass {item['name']} to clincalc in {item.get('unit')}")
        value = item["value"]
        # Only the external Python binding receives native numeric types.
        if name == "sex":
            args[name] = value
        elif name == "age":
            args[name] = int(value)
        else:
            args[name] = float(value)
        if name == "creatinine":
            args["creatinine_unit"] = unit
    return args


def compare(calculate):
    for rule, (tool, ids) in CASES.items():
        suite = json.loads((ROOT / "vectors" / f"{rule}.json").read_text())
        cases = {case["case_id"]: case for case in suite["cases"]}
        for case_id in ids:
            case = cases[case_id]
            output, = case["expect"]["outputs"]
            args = arguments(case["inputs"])
            row = dict(rule=rule, case=case_id, expected=output["value"], unit=output["unit"],
                       tool=tool, inputs=case["inputs"], rule_digest=suite["rule_digest"])
            try:
                reply = calculate(tool, args)
            except ValueError as error:
                yield dict(row, returned=None, reason="input_rejected", error=str(error))
                continue
            value = str(reply["result"])
            verdict = score_calculation(
                rule, case["inputs"], [{**output, "value": value}],
                case_id=case_id, candidate_id=f"clincalc-{tool}",
            )["record"]["verdict"]
            if verdict["expected"] != [output] or verdict["rule_digest"] != suite["rule_digest"]:
                raise ValueError(f"Reference drift for {case_id}")
            yield dict(row, returned=value, places=max(0, -Decimal(value).as_tuple().exponent),
                       reason=",".join(verdict["reason_codes"]), reference=reply["reference"])


def main():
    import clincalc

    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--json", action="store_true", help="Include inputs and formula references")
    mode.add_argument("--check", action="store_true", help="Compare with the checked-in CSV snapshot")
    args = parser.parse_args()
    release = version("clincalc")
    if release != "0.6.1":
        sys.exit(f"Expected clincalc 0.6.1, found {release}")
    rows = list(compare(clincalc.calculate))
    if args.json:
        print(json.dumps({"clincalc": release, "rows": rows}, indent=2))
        return
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=["rule", "case", "expected", "unit", "returned",
                            "places", "reason", "error"], extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    print(buf.getvalue(), end="")
    if args.check and buf.getvalue() != (HERE / "results.csv").read_text():
        sys.exit("Comparison differs from results.csv. Inspect the inputs and policies before updating.")


if __name__ == "__main__":
    main()
