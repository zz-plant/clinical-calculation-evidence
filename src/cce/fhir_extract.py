"""Deterministic FHIR R4 Bundle -> CCE case extractor.

Extracts standard LOINC Observation quantities and Patient demographics without
LLM parsing, preserves exact decimal strings and UCUM unit codes, skips
non-final Observations (no silent coercion of unresolved labs), and records
source FHIR resource references.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

from .rules import get_rule

# Standard LOINC codes mapped to CCE rule input names.
LOINC_TO_INPUTS: dict[str, tuple[str, ...]] = {
    "29463-7": ("weight_kg",),
    "8302-2": ("height_cm", "height_in"),
    "2160-0": ("serum_creatinine",),
    "2951-2": ("sodium",),
    "2075-0": ("chloride",),
    "1963-8": ("bicarbonate",),
    "1751-7": ("albumin",),
    "17861-6": ("calcium",),
    "8480-6": ("sbp",),
    "8462-4": ("dbp",),
    "2703-7": ("pao2",),
    "3150-0": ("fio2",),
    "8634-8": ("qt",),
    "8867-4": ("heart_rate",),
}

FINAL_OBSERVATION_STATUSES = frozenset({"final", "amended", "corrected"})


def _parse_iso_date(raw: Any) -> date | None:
    if not isinstance(raw, str) or len(raw) < 10:
        return None
    try:
        return date.fromisoformat(raw[:10])
    except ValueError:
        return None


def _age_years(birth_date: date, ref_date: date) -> int | None:
    if ref_date < birth_date:
        return None
    years = ref_date.year - birth_date.year
    if (ref_date.month, ref_date.day) < (birth_date.month, birth_date.day):
        years -= 1
    return years


def _decimal_string(raw: Any) -> str | None:
    if isinstance(raw, bool) or raw is None:
        return None
    try:
        d = Decimal(str(raw))
    except Exception:
        return None
    if not d.is_finite():
        return None
    return str(raw)


def _loinc_codes(obs: dict[str, Any]) -> list[str]:
    code_obj = obs.get("code")
    if not isinstance(code_obj, dict):
        return []
    codings = code_obj.get("coding")
    if not isinstance(codings, list):
        return []
    codes: list[str] = []
    for coding in codings:
        if not isinstance(coding, dict):
            continue
        code = coding.get("code")
        system = coding.get("system", "")
        if isinstance(code, str) and (not system or "loinc" in str(system).lower()):
            codes.append(code)
    return codes


def _iter_resources(bundle: dict[str, Any]) -> list[dict[str, Any]]:
    if bundle.get("resourceType") == "Bundle" and isinstance(bundle.get("entry"), list):
        out: list[dict[str, Any]] = []
        for entry in bundle["entry"]:
            if isinstance(entry, dict) and isinstance(entry.get("resource"), dict):
                out.append(entry["resource"])
        return out
    if isinstance(bundle.get("resourceType"), str):
        return [bundle]
    return []


def extract_case_from_fhir_bundle(
    bundle: dict[str, Any],
    rule_id: str,
    *,
    reference_date: str | None = None,
    overrides: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Build a CCE case object from a synthetic FHIR R4 Bundle for `rule_id`.

    Returns a dictionary containing:
      - `case`: `{ "rule_id": ..., "rule_version": ..., "inputs": [...] }`
      - `sources`: map of input name -> source FHIR resource reference & code
      - `missing_inputs`: required rule inputs not found in the Bundle or overrides
      - `skipped_observations`: non-final or value-less matching Observations
    """
    rule = get_rule(rule_id)
    if rule is None:
        return {"status": "invalid", "error": f"unknown rule: {rule_id}"}

    required_names = [spec.name for spec in rule.inputs]
    required_set = set(required_names)
    resources = _iter_resources(bundle)

    patient: dict[str, Any] | None = None
    best_obs: dict[str, tuple[str, dict[str, Any], str]] = {}  # input_name -> (effective_ts, obs, loinc)
    seen_final: dict[str, list[tuple[str, dict[str, Any], str]]] = {}
    latest_obs_date: date | None = None
    skipped: list[dict[str, Any]] = []

    for res in resources:
        rtype = res.get("resourceType")
        if rtype == "Patient" and patient is None:
            patient = res
            continue
        if rtype != "Observation":
            continue

        codes = _loinc_codes(res)
        matched_inputs: list[tuple[str, str]] = []
        for code in codes:
            for target in LOINC_TO_INPUTS.get(code, ()):
                if target in required_set:
                    matched_inputs.append((target, code))
        if not matched_inputs:
            continue

        status = res.get("status")
        vq = res.get("valueQuantity")
        val_str = _decimal_string(vq.get("value")) if isinstance(vq, dict) else None
        unit_code = vq.get("code") or vq.get("unit") if isinstance(vq, dict) else None

        if status not in FINAL_OBSERVATION_STATUSES:
            skipped.append(
                {
                    "reference": f"Observation/{res.get('id', 'unknown')}",
                    "status": status,
                    "loinc": matched_inputs[0][1],
                    "reason": "non_final_status",
                }
            )
            continue
        if val_str is None or not isinstance(unit_code, str) or not unit_code:
            skipped.append(
                {
                    "reference": f"Observation/{res.get('id', 'unknown')}",
                    "status": status,
                    "loinc": matched_inputs[0][1],
                    "reason": "missing_quantity_or_unit",
                }
            )
            continue

        eff = str(res.get("effectiveDateTime") or res.get("issued") or "")
        eff_date = _parse_iso_date(eff)
        if eff_date is not None and (latest_obs_date is None or eff_date > latest_obs_date):
            latest_obs_date = eff_date

        for target, code in matched_inputs:
            seen_final.setdefault(target, []).append((eff, res, code))
            prev = best_obs.get(target)
            if prev is None or eff >= prev[0]:
                best_obs[target] = (eff, res, code)

    conflicting: list[dict[str, Any]] = []
    for target, entries in seen_final.items():
        if len(entries) < 2:
            continue
        latest_ts = max(e[0] for e in entries)
        at_latest = [e for e in entries if e[0] == latest_ts]
        distinct_pairs = {
            (
                _decimal_string(obs["valueQuantity"].get("value")),
                str(obs["valueQuantity"].get("code") or obs["valueQuantity"].get("unit")),
            )
            for _, obs, _ in at_latest
        }
        if len(distinct_pairs) > 1:
            conflicting.append(
                {
                    "input": target,
                    "effectiveDateTime": latest_ts,
                    "observations": [
                        {
                            "reference": f"Observation/{obs.get('id', 'unknown')}",
                            "loinc": code,
                            "value": _decimal_string(obs["valueQuantity"].get("value")),
                            "unit": str(obs["valueQuantity"].get("code") or obs["valueQuantity"].get("unit")),
                        }
                        for _, obs, code in at_latest
                    ],
                }
            )

    extracted: dict[str, dict[str, Any]] = {}
    sources: dict[str, dict[str, Any]] = {}

    for target, (eff, obs, code) in best_obs.items():
        vq = obs["valueQuantity"]
        val_str = _decimal_string(vq.get("value"))
        unit_code = str(vq.get("code") or vq.get("unit"))
        extracted[target] = {"name": target, "value": val_str, "unit": unit_code}
        sources[target] = {
            "reference": f"Observation/{obs.get('id', 'unknown')}",
            "loinc": code,
            "status": obs.get("status"),
            **({"effectiveDateTime": eff} if eff else {}),
        }

    if patient is not None:
        pat_ref = f"Patient/{patient.get('id', 'unknown')}"
        if "sex" in required_set and patient.get("gender") in ("male", "female"):
            extracted["sex"] = {"name": "sex", "value": patient["gender"]}
            sources["sex"] = {"reference": pat_ref, "field": "gender"}
        if "age_years" in required_set:
            bdate = _parse_iso_date(patient.get("birthDate"))
            ref = _parse_iso_date(reference_date) if reference_date else latest_obs_date
            if bdate is not None and ref is not None:
                age = _age_years(bdate, ref)
                if age is not None:
                    extracted["age_years"] = {"name": "age_years", "value": str(age), "unit": "a"}
                    sources["age_years"] = {
                        "reference": pat_ref,
                        "field": "birthDate",
                        "referenceDate": ref.isoformat(),
                    }

    if overrides:
        for item in overrides:
            if isinstance(item, dict) and isinstance(item.get("name"), str) and item["name"] in required_set:
                name = item["name"]
                entry: dict[str, Any] = {"name": name, "value": item.get("value")}
                if item.get("unit") is not None:
                    entry["unit"] = item["unit"]
                extracted[name] = entry
                sources[name] = {"reference": "override"}

    inputs = [extracted[name] for name in required_names if name in extracted]
    missing = [name for name in required_names if name not in extracted]
    status = "conflict" if conflicting else ("ok" if not missing else "incomplete")

    return {
        "status": status,
        "case": {
            "rule_id": rule.id,
            "rule_version": rule.version,
            "inputs": inputs,
        },
        "sources": sources,
        "missing_inputs": missing,
        "skipped_observations": skipped,
        "conflicting_observations": conflicting,
    }
