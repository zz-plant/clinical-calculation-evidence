#!/usr/bin/env python3
"""Demonstrate CCE failing closed on messy/incomplete FHIR R4 feeds via MCP."""

from __future__ import annotations

import json
from cce.mcp import call_tool


def main() -> int:
    # 1. Incomplete feed: serum creatinine is preliminary (non-final)
    incomplete_bundle = {
        "resourceType": "Bundle",
        "type": "collection",
        "entry": [
            {"resource": {"resourceType": "Patient", "id": "pat-messy-1", "gender": "female", "birthDate": "1960-05-10"}},
            {
                "resource": {
                    "resourceType": "Observation",
                    "id": "obs-cr-prelim",
                    "status": "preliminary",
                    "effectiveDateTime": "2026-12-29T08:00:00Z",
                    "code": {"coding": [{"system": "http://loinc.org", "code": "2160-0"}]},
                    "valueQuantity": {"value": 0.9, "code": "mg/dL"},
                }
            },
        ],
    }
    res_incomplete = call_tool(
        "cce_extract_fhir",
        {"bundle": incomplete_bundle, "rule_id": "egfr_ckd_epi_2021", "reference_date": "2026-12-29"},
    )
    assert res_incomplete["status"] == "incomplete"
    assert "serum_creatinine" in res_incomplete["missing_inputs"]

    # 2. Conflicting feed: two final weights at the same timestamp with conflicting units
    conflicting_bundle = {
        "resourceType": "Bundle",
        "type": "collection",
        "entry": [
            {"resource": {"resourceType": "Patient", "id": "pat-messy-2", "gender": "male", "birthDate": "2020-01-01"}},
            {
                "resource": {
                    "resourceType": "Observation",
                    "id": "obs-wt-lb",
                    "status": "final",
                    "effectiveDateTime": "2026-12-29T08:00:00Z",
                    "code": {"coding": [{"system": "http://loinc.org", "code": "29463-7"}]},
                    "valueQuantity": {"value": 44, "code": "[lb_av]"},
                }
            },
            {
                "resource": {
                    "resourceType": "Observation",
                    "id": "obs-wt-kg",
                    "status": "final",
                    "effectiveDateTime": "2026-12-29T08:00:00Z",
                    "code": {"coding": [{"system": "http://loinc.org", "code": "29463-7"}]},
                    "valueQuantity": {"value": 44, "code": "kg"},
                }
            },
        ],
    }
    res_conflict = call_tool(
        "cce_extract_fhir",
        {"bundle": conflicting_bundle, "rule_id": "pediatric_mg_kg_dose"},
    )
    assert res_conflict["status"] == "conflict"
    assert len(res_conflict["conflicting_observations"]) == 1

    # 3. Clean [lb_av] weight, but model drops the unit and proposes 660 mg instead of 299 mg
    res_verify = call_tool(
        "cce_verify",
        {
            "case": {
                "rule_id": "pediatric_mg_kg_dose",
                "inputs": [
                    {"name": "weight_kg", "value": "44", "unit": "[lb_av]"},
                    {"name": "dose_per_kg", "value": "15", "unit": "mg/kg"},
                    {"name": "max_single_dose", "value": "1000", "unit": "mg"},
                ],
            },
            "candidate": {
                "outputs": [{"name": "dose", "value": "660", "unit": "mg"}],
            },
        },
    )
    assert res_verify["verdict"]["status"] == "fail"
    assert "value_mismatch" in res_verify["verdict"]["reason_codes"]

    print(
        json.dumps(
            {
                "incomplete_lab": {
                    "status": res_incomplete["status"],
                    "missing_inputs": res_incomplete["missing_inputs"],
                    "skipped_observations": res_incomplete["skipped_observations"],
                },
                "conflicting_weights": {
                    "status": res_conflict["status"],
                    "conflicting_observations": res_conflict["conflicting_observations"],
                },
                "unit_swap_verify": {
                    "status": res_verify["verdict"]["status"],
                    "reason_codes": res_verify["verdict"]["reason_codes"],
                    "expected": res_verify["verdict"]["expected"],
                    "replay_token": res_verify["witness"]["replay_token"],
                },
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
