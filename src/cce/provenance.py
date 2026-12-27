"""Map a CCE evidence record onto existing provenance vocabularies.

We do not invent a new provenance vocabulary. The record's digests are exposed
through FHIR R4 Provenance and W3C PROV-JSON mappings, and the documentation
in ``spec/mappings.md`` explains each field.
"""

from __future__ import annotations

from typing import Any

from .identity import SCHEMA_VERSION

DEFAULT_RECORDED = "1970-01-01T00:00:00Z"


def _short_id(digest: str | None) -> str:
    if not digest:
        return "none"
    return digest.split(":", 1)[-1][:16]


def to_fhir_provenance(record: dict, recorded: str | None = None) -> dict:
    """Return a FHIR R4 Provenance resource for a CCE record.

    ``recorded`` is required by FHIR (an instant). It is metadata outside the
    hashed verdict; pass an explicit timestamp for deterministic output.
    """
    prov = record.get("provenance", {})
    verdict = record.get("verdict", {})
    witness = record.get("witness")
    timestamp = recorded or record.get("recorded_at") or DEFAULT_RECORDED
    checker = verdict.get("checker", {})

    entities: list[dict] = [
        {
            "role": "source",
            "what": {"identifier": {"system": "urn:cce:case", "value": prov.get("case_digest", "")}},
        },
        {
            "role": "source",
            "what": {"identifier": {"system": "urn:cce:candidate", "value": prov.get("candidate_digest", "")}},
        },
        {
            "role": "source",
            "what": {"identifier": {"system": "urn:cce:rule", "value": prov.get("rule_digest", "")}},
        },
        {
            "role": "derivation",
            "what": {"identifier": {"system": "urn:cce:verdict", "value": prov.get("verdict_digest", "")}},
        },
    ]
    if witness is not None and prov.get("witness_digest"):
        entities.append(
            {
                "role": "derivation",
                "what": {"identifier": {"system": "urn:cce:witness", "value": prov.get("witness_digest", "")}},
            }
        )

    resource: dict[str, Any] = {
        "resourceType": "Provenance",
        "id": "cce-" + _short_id(prov.get("verdict_digest")),
        "meta": {
            "profile": ["http://hl7.org/fhir/StructureDefinition/Provenance"],
            "tag": [{"system": "urn:cce:schema", "code": SCHEMA_VERSION}],
        },
        "target": [
            {
                "identifier": {
                    "system": "urn:cce:case",
                    "value": prov.get("case_digest", ""),
                }
            },
            {
                "identifier": {
                    "system": "urn:cce:candidate",
                    "value": prov.get("candidate_digest", ""),
                }
            },
        ],
        "recorded": timestamp,
        "activity": {
            "coding": [
                {
                    "system": "http://terminology.hl7.org/CodeSystem/v3-DataOperation",
                    "code": "VERIFY",
                    "display": "verify",
                }
            ]
        },
        "agent": [
            {
                "type": {
                    "coding": [
                        {
                            "system": "http://terminology.hl7.org/CodeSystem/provenance-participant-type",
                            "code": "verifier",
                            "display": "Verifier",
                        },
                        {
                            "system": "urn:cce:agent",
                            "code": "checker",
                            "display": "CCE reference checker",
                        },
                    ]
                },
                "who": {
                    "type": "Device",
                    "display": f"{checker.get('name', 'cce-reference')} {checker.get('version', '')}".strip(),
                    "identifier": {
                        "system": "urn:cce:toolchain",
                        "value": prov.get("toolchain_digest", ""),
                    },
                },
            }
        ],
        "entity": entities,
    }

    if verdict.get("reason_codes"):
        resource["reason"] = [
            {"coding": [{"system": "urn:cce:reason", "code": code}]} for code in verdict["reason_codes"]
        ]
    return resource


def to_w3c_prov(record: dict, generated_at: str | None = None) -> dict:
    """Return a W3C PROV-JSON mapping of a CCE record."""
    prov = record.get("provenance", {})
    verdict = record.get("verdict", {})
    timestamp = generated_at or record.get("recorded_at") or DEFAULT_RECORDED
    checker = verdict.get("checker", {})

    entity: dict[str, dict] = {
        "cce:case": {"prov:value": prov.get("case_digest")},
        "cce:candidate": {"prov:value": prov.get("candidate_digest")},
        "cce:rule": {
            "prov:value": prov.get("rule_digest"),
            "cce:ruleVersion": prov.get("rule_version"),
        },
        "cce:verdict": {
            "prov:value": prov.get("verdict_digest"),
            "cce:status": verdict.get("status"),
            "cce:reasonCodes": list(verdict.get("reason_codes", [])),
        },
    }
    if prov.get("witness_digest"):
        entity["cce:witness"] = {"prov:value": prov.get("witness_digest")}

    used = [
        {"prov:entity": "cce:case"},
        {"prov:entity": "cce:candidate"},
        {"prov:entity": "cce:rule"},
    ]
    was_derived_from: dict[str, dict] = {
        "cce:verdict": {"prov:entity": "cce:case"},
    }
    if prov.get("witness_digest"):
        used.append({"prov:entity": "cce:witness"})
        was_derived_from["cce:witness"] = {"prov:entity": "cce:verdict"}

    return {
        "prefix": {
            "cce": "urn:cce:",
            "prov": "http://www.w3.org/ns/prov#",
        },
        "entity": entity,
        "activity": {
            "cce:verify": {
                "prov:startTime": timestamp,
                "prov:endTime": timestamp,
                "cce:seed": prov.get("seed"),
                "cce:toolchain": prov.get("toolchain_digest"),
            }
        },
        "agent": {
            "cce:checker": {
                "prov:label": checker.get("name", "cce-reference"),
                "cce:version": checker.get("version"),
            }
        },
        "wasAssociatedWith": {
            "cce:verify": {"prov:agent": "cce:checker"},
        },
        "used": {"cce:verify": used},
        "wasGeneratedBy": {
            "cce:verdict": {"prov:entity": "cce:verdict", "prov:activity": "cce:verify"},
            **(
                {"cce:witness": {"prov:entity": "cce:witness", "prov:activity": "cce:verify"}}
                if prov.get("witness_digest")
                else {}
            ),
        },
        "wasDerivedFrom": was_derived_from,
    }
