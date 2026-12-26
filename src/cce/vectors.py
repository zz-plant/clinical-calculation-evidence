"""Conformance vector runner.

Vector suites are language-independent: any implementation of the CCE rule
core can read the same JSON files and check its outputs and verdicts. This
module runs them against the Python reference implementation.
"""

from __future__ import annotations

import json
from pathlib import Path

from .engine import SCHEMA_VERSION, evaluate_rule, replay_token, verify
from .rules import get_rule


def _outputs_to_map(outputs: list[dict] | None) -> dict:
    if not outputs:
        return {}
    return {o.get("name"): (o.get("value"), o.get("unit")) for o in outputs if isinstance(o, dict)}


def _run_case(rule, case: dict) -> dict:
    inputs = case.get("inputs")
    candidate = case.get("candidate")
    case_id = case.get("case_id", "")

    if candidate is None:
        eval_result = evaluate_rule(rule.id, inputs)
        if eval_result.status == "ok":
            return {
                "case_id": case_id,
                "status": "computed",
                "reason_codes": ["value_match"],
                "outputs": eval_result.expected_outputs,
                "witness": None,
            }
        status = "invalid" if eval_result.status == "invalid" else "error"
        return {
            "case_id": case_id,
            "status": status,
            "reason_codes": eval_result.reason_codes,
            "outputs": None,
            "witness": None,
        }

    case_obj = {
        "schema_version": SCHEMA_VERSION,
        "case_id": case_id or "vector",
        "rule_id": rule.id,
        "inputs": inputs,
        "seed": case.get("seed", 0),
    }
    candidate_obj = {
        "schema_version": SCHEMA_VERSION,
        "candidate_id": case_id or "vector",
        "rule_id": rule.id,
        "outputs": candidate.get("outputs", []),
    }
    verdict, witness = verify(case_obj, candidate_obj)
    return {
        "case_id": case_id,
        "status": verdict["status"],
        "reason_codes": verdict["reason_codes"],
        "outputs": verdict.get("expected"),
        "witness": witness,
    }


def _compare_case(case: dict, result: dict) -> list[str]:
    problems: list[str] = []
    expect = case.get("expect", {})

    if result["status"] != expect.get("status"):
        problems.append(f"status: got {result['status']!r}, want {expect.get('status')!r}")

    want_codes = sorted(set(expect.get("reason_codes", [])))
    got_codes = sorted(set(result.get("reason_codes", [])))
    if want_codes and got_codes != want_codes:
        problems.append(f"reason_codes: got {got_codes}, want {want_codes}")

    if "outputs" in expect:
        want_outputs = _outputs_to_map(expect.get("outputs"))
        got_outputs = _outputs_to_map(result.get("outputs"))
        if got_outputs != want_outputs:
            problems.append(f"outputs: got {got_outputs}, want {want_outputs}")

    want_witness_kind = expect.get("witness_kind")
    witness = result.get("witness")
    if want_witness_kind:
        if witness is None:
            problems.append(f"witness: expected kind {want_witness_kind!r}, got none")
        elif witness.get("kind") != want_witness_kind:
            problems.append(f"witness: got kind {witness.get('kind')!r}, want {want_witness_kind!r}")
        else:
            token = witness.get("replay_token")
            if not isinstance(token, str):
                problems.append("witness: missing replay_token")
            else:
                replayed = replay_token(token)
                replayed_status = (
                    replayed.get("verdict", {}).get("status")
                    if isinstance(replayed.get("verdict"), dict)
                    else replayed.get("status")
                )
                if replayed_status != result["status"]:
                    problems.append(
                        f"witness replay: got status {replayed_status!r}, want {result['status']!r}"
                    )
    elif witness is not None and expect.get("status") in ("computed", "pass"):
        problems.append(f"unexpected witness of kind {witness.get('kind')!r}")

    return problems


def run_vector_suite(suite: dict) -> dict:
    rule_id = suite.get("rule_id")
    rule = get_rule(rule_id) if isinstance(rule_id, str) else None
    failures: list[dict] = []
    if rule is None:
        return {
            "rule_id": rule_id,
            "cases": len(suite.get("cases", [])),
            "failures": [{"case_id": None, "problems": [f"unknown rule: {rule_id}"]}],
        }

    if suite.get("rule_digest") and suite["rule_digest"] != rule.digest():
        failures.append(
            {
                "case_id": None,
                "problems": [
                    "rule_digest in vector suite does not match the current rule specification; regenerate vectors"
                ],
            }
        )
    if suite.get("rule_version") and suite["rule_version"] != rule.version:
        failures.append(
            {
                "case_id": None,
                "problems": [
                    f"rule_version in vector suite is {suite['rule_version']!r}, current is {rule.version!r}"
                ],
            }
        )
    if suite.get("schema_version") and suite["schema_version"] != SCHEMA_VERSION:
        failures.append(
            {
                "case_id": None,
                "problems": [f"schema_version in vector suite is {suite['schema_version']!r}"],
            }
        )

    cases = suite.get("cases", [])
    for case in cases:
        result = _run_case(rule, case)
        problems = _compare_case(case, result)
        if problems:
            failures.append({"case_id": case.get("case_id"), "problems": problems})

    return {"rule_id": rule_id, "cases": len(cases), "failures": failures}


def load_vector_suites(vectors_dir: Path) -> list[tuple[Path, dict]]:
    suites: list[tuple[Path, dict]] = []
    for path in sorted(vectors_dir.glob("*.json")):
        if path.name.startswith("."):
            continue
        try:
            suite = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(suite, dict) and "rule_id" in suite and "cases" in suite:
            suites.append((path, suite))
    return suites


def run_all_vectors(vectors_dir: Path) -> dict:
    suites = load_vector_suites(vectors_dir)
    results = []
    total_cases = 0
    total_failures = 0
    for path, suite in suites:
        result = run_vector_suite(suite)
        result["file"] = path.name
        total_cases += result["cases"]
        total_failures += len(result["failures"])
        results.append(result)
    return {
        "status": "pass" if total_failures == 0 and suites else "fail",
        "suites": len(suites),
        "cases": total_cases,
        "failures": total_failures,
        "results": results,
    }
