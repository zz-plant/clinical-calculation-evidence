"""Command-line interface for CCE."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .engine import build_record, replay_token, verify
from .fuzz import fuzz_rule
from .identity import SCHEMA_VERSION, TOOLCHAIN_DIGEST, VERSION
from .provenance import to_fhir_provenance, to_w3c_prov
from .rules import get_rule, list_rules
from .vectors import run_all_vectors

EXIT_PASS = 0
EXIT_FAIL = 1
EXIT_INVALID = 2
EXIT_ERROR = 3

def _default_vectors_dir() -> Path:
    env = os.environ.get("CCE_VECTORS_DIR")
    if env:
        return Path(env)
    repo = Path(__file__).resolve().parent.parent.parent / "vectors"
    if repo.is_dir():
        return repo
    installed = Path(sys.prefix) / "share" / "cce" / "vectors"
    if installed.is_dir():
        return installed
    return repo


def _status_exit(status: str) -> int:
    return {
        "pass": EXIT_PASS,
        "computed": EXIT_PASS,
        "fail": EXIT_FAIL,
        "invalid": EXIT_INVALID,
        "error": EXIT_ERROR,
    }.get(status, EXIT_ERROR)


def _print_json(obj) -> None:
    print(json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False))


def _read_json(path: str):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def cmd_list_rules(args) -> int:
    rules = list_rules()
    if args.json:
        _print_json(
            [
                {
                    "rule_id": r.id,
                    "rule_version": r.version,
                    "title": r.title,
                    "rule_digest": r.digest(),
                }
                for r in rules
            ]
        )
    else:
        for r in rules:
            print(f"{r.id}\t{r.version}\t{r.title}")
    return EXIT_PASS


def cmd_show_rule(args) -> int:
    rule = get_rule(args.rule_id)
    if rule is None:
        print(f"unknown rule: {args.rule_id}", file=sys.stderr)
        return EXIT_INVALID
    out = {"rule_digest": rule.digest(), **rule.spec()}
    if args.json:
        _print_json(out)
    else:
        print(f"{rule.title} ({rule.id} {rule.version})")
        print(f"digest: {rule.digest()}")
        print(f"formula: {rule.formula}")
        print(f"citation: {rule.citation.authors}. {rule.citation.title}. {rule.citation.source}.")
        print(f"rounding: {rule.rounding_policy}")
        print("inputs:")
        for i in rule.inputs:
            unit = f" [{i.unit}]" if i.unit else ""
            bounds = ""
            if i.kind == "decimal":
                bounds = f" ({i.minimum}..{i.maximum})"
            elif i.kind == "enum":
                bounds = f" ({'|'.join(i.choices)})"
            print(f"  - {i.name}: {i.kind}{unit}{bounds}")
        print("outputs:")
        for o in rule.outputs:
            print(f"  - {o.name}: {o.unit}, {o.places} places, {o.rounding}")
    return EXIT_PASS


def cmd_verify(args) -> int:
    try:
        case = _read_json(args.case)
        candidate = _read_json(args.candidate)
    except Exception as exc:
        print(f"error reading input: {exc}", file=sys.stderr)
        return EXIT_ERROR

    record = build_record(case, candidate, recorded_at=args.recorded)
    if args.out:
        Path(args.out).write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if args.json:
        _print_json(record)
    else:
        verdict = record["verdict"]
        print(f"status: {verdict['status']}")
        print(f"reason_codes: {', '.join(verdict['reason_codes'])}")
        print(f"explanation: {verdict['explanation']}")
        if "expected" in verdict:
            exp = ", ".join(f"{o['name']}={o['value']} {o['unit']}" for o in verdict["expected"])
            print(f"expected: {exp}")
        if "witness" in record:
            print(f"witness: {record['witness']['kind']}")
            print(f"replay: {record['witness']['replay_token']}")
    return _status_exit(record["verdict"]["status"])


def cmd_replay(args) -> int:
    result = replay_token(args.token)
    if args.format == "fhir" and "verdict" in result:
        _print_json(to_fhir_provenance(result, recorded=args.recorded))
    elif args.format == "prov" and "verdict" in result:
        _print_json(to_w3c_prov(result, generated_at=args.recorded))
    elif args.json or args.format == "json":
        _print_json(result)
    else:
        verdict = result.get("verdict") if isinstance(result.get("verdict"), dict) else result
        status = verdict.get("status", "error")
        print(f"status: {status}")
        print(f"reason_codes: {', '.join(verdict.get('reason_codes', []))}")
        if verdict.get("explanation"):
            print(f"explanation: {verdict['explanation']}")
        witness = result.get("witness")
        if witness:
            print(f"witness: {witness.get('kind')}")
            print(f"replay: {witness.get('replay_token')}")
    verdict_for_exit = result.get("verdict") if isinstance(result.get("verdict"), dict) else result
    return _status_exit(verdict_for_exit.get("status", "error"))


def cmd_fuzz(args) -> int:
    result = fuzz_rule(args.rule_id, seed=args.seed, trials=args.trials)
    if args.json:
        _print_json(result)
    else:
        print(f"status: {result['status']}")
        print(f"rule: {result.get('rule_id')} seed: {result.get('seed')} trials: {result.get('trials')}")
        print(f"explanation: {result.get('explanation')}")
        witness = result.get("witness")
        if witness:
            print(f"invariant: {witness.get('invariant')}")
            print(f"inputs: {json.dumps(witness.get('inputs'), sort_keys=True)}")
            print(f"replay: {witness.get('replay_token')}")
    return _status_exit(result["status"])


def cmd_vectors(args) -> int:
    vectors_dir = Path(args.dir) if args.dir else _default_vectors_dir()
    if not vectors_dir.is_dir():
        # Allow running from an installed package without the repo checkout.
        print(f"vectors directory not found: {vectors_dir}", file=sys.stderr)
        return EXIT_ERROR
    result = run_all_vectors(vectors_dir)
    if args.json:
        _print_json(result)
    else:
        print(f"status: {result['status']}")
        print(f"suites: {result['suites']} cases: {result['cases']} failures: {result['failures']}")
        for suite in result["results"]:
            mark = "ok" if not suite["failures"] else "FAIL"
            print(f"  [{mark}] {suite['file']}: {suite['cases']} cases")
            for failure in suite["failures"]:
                print(f"    - {failure['case_id']}: {'; '.join(failure['problems'])}")
    return EXIT_PASS if result["status"] == "pass" else EXIT_FAIL


def cmd_provenance(args) -> int:
    try:
        record = _read_json(args.record)
    except Exception as exc:
        print(f"error reading record: {exc}", file=sys.stderr)
        return EXIT_ERROR
    if args.format == "fhir":
        out = to_fhir_provenance(record, recorded=args.recorded)
    else:
        out = to_w3c_prov(record, generated_at=args.recorded)
    _print_json(out)
    return EXIT_PASS


def cmd_self_check(args) -> int:
    vectors_dir = Path(args.vectors_dir) if args.vectors_dir else _default_vectors_dir()
    failures: list[str] = []
    if vectors_dir.is_dir():
        vec = run_all_vectors(vectors_dir)
        if vec["status"] != "pass":
            failures.append(f"vectors: {vec['failures']} failing cases")
    else:
        failures.append(f"vectors directory not found: {vectors_dir}")

    fuzz_summary = []
    for rule in list_rules():
        for seed in range(args.seeds):
            res = fuzz_rule(rule.id, seed=seed, trials=args.trials)
            fuzz_summary.append(
                {"rule_id": rule.id, "seed": seed, "status": res["status"], "trials": res.get("trials")}
            )
            if res["status"] != "pass":
                failures.append(f"fuzz {rule.id} seed {seed}: {res['status']}")

    result = {
        "status": "pass" if not failures else "fail",
        "schema_version": SCHEMA_VERSION,
        "version": VERSION,
        "toolchain_digest": TOOLCHAIN_DIGEST,
        "rules": len(list_rules()),
        "fuzz": fuzz_summary,
        "failures": failures,
    }
    if args.json:
        _print_json(result)
    else:
        print(f"status: {result['status']}")
        print(f"rules: {result['rules']} fuzz runs: {len(fuzz_summary)}")
        for failure in failures:
            print(f"  - {failure}")
    return EXIT_PASS if not failures else EXIT_FAIL


def cmd_manifest_verify(args) -> int:
    from .manifest import verify_run_manifest
    try:
        doc = _read_json(args.file)
    except Exception as exc:
        print(f"error reading manifest: {exc}", file=sys.stderr)
        return EXIT_ERROR
    result = verify_run_manifest(doc, strict=args.strict)
    if args.json:
        _print_json(result)
    else:
        print(f"valid: {result['valid']}")
        print(f"strict_ok: {result['strict_ok']}")
        for warning in result["warnings"]:
            print(f"warning: {warning}")
        for error in result["errors"]:
            print(f"error: {error}")
    if not result["valid"] or (args.strict and not result["strict_ok"]):
        return EXIT_FAIL
    return EXIT_PASS


def cmd_diff_verify(args) -> int:
    from .manifest import verify_diff_receipt
    try:
        doc = _read_json(args.file)
        before = _read_json(args.before) if args.before else None
        after = _read_json(args.after) if args.after else None
    except Exception as exc:
        print(f"error reading receipt: {exc}", file=sys.stderr)
        return EXIT_ERROR
    result = verify_diff_receipt(doc, before=before, after=after, strict=args.strict, require_heavy=args.require_heavy)
    if args.json:
        _print_json(result)
    else:
        print(f"valid: {result['valid']}")
        print(f"strict_ok: {result['strict_ok']}")
        print(f"heavy_checks_skipped: {result.get('heavy_checks_skipped', False)}")
        for warning in result["warnings"]:
            print(f"warning: {warning}")
        for error in result["errors"]:
            print(f"error: {error}")
    if not result["valid"] or (args.strict and not result["strict_ok"]):
        return EXIT_FAIL
    return EXIT_PASS


def _default_fixtures_dir() -> Path:
    env = os.environ.get("CCE_FIXTURES_DIR")
    if env:
        return Path(env)
    repo = Path(__file__).resolve().parent.parent.parent / "contracts" / "fixtures" / "v1"
    if repo.is_dir():
        return repo
    installed = Path(sys.prefix) / "share" / "cce" / "contracts" / "fixtures" / "v1"
    return installed if installed.is_dir() else repo


def cmd_compat(args) -> int:
    from .compat import verify_fixtures
    fixtures = Path(args.fixtures) if args.fixtures else _default_fixtures_dir()
    if not fixtures.is_dir():
        print(f"fixtures directory not found: {fixtures}", file=sys.stderr)
        return EXIT_ERROR
    result = verify_fixtures(fixtures)
    if args.json:
        _print_json(result)
    else:
        print(f"status: {result['status']} ({len(result['checks'])} checks)")
        for failure in result["failures"]:
            print(f"  - {failure}")
    return EXIT_PASS if result["status"] == "pass" else EXIT_FAIL


def cmd_version(args) -> int:
    out = {
        "version": VERSION,
        "schema_version": SCHEMA_VERSION,
        "toolchain_digest": TOOLCHAIN_DIGEST,
    }
    if args.json:
        _print_json(out)
    else:
        print(f"cce {VERSION} (schema {SCHEMA_VERSION})")
        print(f"toolchain: {TOOLCHAIN_DIGEST}")
    return EXIT_PASS


def cmd_mcp(args) -> int:
    from .mcp import run_http_server, run_stdio_server

    if args.http_port is not None:
        run_http_server(host=args.http_host, port=args.http_port)
        return EXIT_PASS
    run_stdio_server()
    return EXIT_PASS


def cmd_sarif(args) -> int:
    from .integrations import record_to_sarif

    try:
        doc = _read_json(args.record)
    except Exception as exc:
        print(f"error reading record: {exc}", file=sys.stderr)
        return EXIT_ERROR
    sarif = record_to_sarif(doc)
    if args.out:
        Path(args.out).write_text(json.dumps(sarif, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    else:
        _print_json(sarif)
    return EXIT_PASS


def cmd_extract_fhir(args) -> int:
    from .fhir_extract import extract_case_from_fhir_bundle

    try:
        bundle = _read_json(args.bundle)
    except Exception as exc:
        print(f"error reading bundle: {exc}", file=sys.stderr)
        return EXIT_ERROR
    result = extract_case_from_fhir_bundle(
        bundle,
        args.rule,
        reference_date=args.reference_date,
    )
    if args.out:
        Path(args.out).write_text(json.dumps(result["case"], indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if args.json or not args.out:
        _print_json(result)
    if result.get("status") == "invalid":
        return EXIT_INVALID
    return EXIT_PASS if result.get("status") == "ok" else EXIT_FAIL


def _load_tokens_file(path: str) -> list[str]:
    text = Path(path).read_text(encoding="utf-8").strip()
    if not text:
        return []
    if text.startswith("[") or text.startswith("{"):
        parsed = json.loads(text)
        if isinstance(parsed, list):
            return [str(t) for t in parsed]
        if isinstance(parsed, dict) and isinstance(parsed.get("tokens"), list):
            return [str(t) for t in parsed["tokens"]]
        raise ValueError("JSON tokens file must be a list of strings or an object with a 'tokens' list")
    return [line.strip() for line in text.splitlines() if line.strip() and not line.strip().startswith("#")]


def cmd_diff_rules(args) -> int:
    from .release_diff import diff_rule_manifests

    try:
        baseline = _read_json(args.baseline)
        tokens = _load_tokens_file(args.tokens) if args.tokens else None
        report = diff_rule_manifests(baseline, tokens=tokens)
    except Exception as exc:
        print(f"error diffing rules: {exc}", file=sys.stderr)
        return EXIT_ERROR

    if args.json:
        _print_json(report)
    else:
        s = report["summary"]
        print(
            f"rules: {s['unchanged']} unchanged, {s['rotated']} rotated, "
            f"{s['added']} added, {s['removed']} removed "
            f"(package {report['package_version']})"
        )
        for item in report["rotated"]:
            compat = "replay ok" if item["replay_compatible"] else "legacy replay tokens reject"
            print(
                f"  rotated  {item['rule_id']}  {item['baseline_version']} -> {item['current_version']}  ({compat})"
            )
        for item in report["added"]:
            print(f"  added    {item['rule_id']}  {item['current_version']}")
        for item in report["removed"]:
            print(f"  removed  {item['rule_id']}  {item['baseline_version']}")
        if s["tokens_checked"]:
            print(f"tokens: {s['tokens_accepted']}/{s['tokens_checked']} accepted, {s['tokens_rejected']} rejected")

    if args.fail_on_rotation and (
        report["summary"]["has_breaking_replay_changes"] or report["summary"]["tokens_rejected"] > 0
    ):
        return EXIT_FAIL
    return EXIT_PASS


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cce", description="Clinical Calculation Evidence reference tool")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("list-rules", help="list rules in the reference core")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_list_rules)

    p = sub.add_parser("show-rule", help="show a rule specification and digest")
    p.add_argument("rule_id")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_show_rule)

    p = sub.add_parser("verify", help="verify a candidate against a case")
    p.add_argument("--case", required=True, help="case JSON file")
    p.add_argument("--candidate", required=True, help="candidate JSON file")
    p.add_argument("--out", help="write the full evidence record to this path")
    p.add_argument("--recorded", help="timestamp to record outside the hashed verdict")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_verify)

    p = sub.add_parser("replay", help="replay a cce1 replay token")
    p.add_argument("token")
    p.add_argument("--format", choices=("json", "fhir", "prov"), default="json")
    p.add_argument("--recorded", help="timestamp for provenance mappings")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_replay)

    p = sub.add_parser("fuzz", help="run seeded property tests for a rule")
    p.add_argument("rule_id")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--trials", type=int, default=500)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_fuzz)

    p = sub.add_parser("vectors", help="run conformance vectors")
    p.add_argument("--dir", help="vectors directory")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_vectors)

    p = sub.add_parser("provenance", help="map an evidence record to FHIR or W3C PROV")
    p.add_argument("--record", required=True)
    p.add_argument("--format", choices=("fhir", "prov"), default="fhir")
    p.add_argument("--recorded", help="timestamp for provenance mappings")
    p.set_defaults(func=cmd_provenance)

    p = sub.add_parser("self-check", help="run vectors and seeded property tests")
    p.add_argument("--trials", type=int, default=200)
    p.add_argument("--seeds", type=int, default=3)
    p.add_argument("--vectors-dir")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_self_check)

    p = sub.add_parser("manifest", help="verify a RunManifest")
    msub = p.add_subparsers(dest="manifest_command", required=True)
    mp = msub.add_parser("verify", help="verify schema, seal, custody warnings")
    mp.add_argument("file")
    mp.add_argument("--strict", action="store_true")
    mp.add_argument("--json", action="store_true")
    mp.set_defaults(func=cmd_manifest_verify)

    p = sub.add_parser("diff", help="verify a DiffReceipt")
    dsub = p.add_subparsers(dest="diff_command", required=True)
    dp = dsub.add_parser("verify", help="verify schema, seal, break-glass, manifest binding")
    dp.add_argument("file")
    dp.add_argument("--before", help="before RunManifest JSON")
    dp.add_argument("--after", help="after RunManifest JSON")
    dp.add_argument("--strict", action="store_true")
    dp.add_argument("--require-heavy", action="store_true", help="run replay/diff gates even for non_clinical")
    dp.add_argument("--json", action="store_true")
    dp.set_defaults(func=cmd_diff_verify)

    p = sub.add_parser("compat", help="run shared cross-repo contract fixtures")
    p.add_argument("--fixtures", help="fixtures directory")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_compat)

    p = sub.add_parser("mcp", help="run the zero-dependency stdio or Streamable HTTP MCP server")
    p.add_argument("--http-port", type=int, default=None, help="serve Streamable HTTP MCP on this port instead of stdio")
    p.add_argument("--http-host", default="127.0.0.1", help="host interface for --http-port (default 127.0.0.1)")
    p.set_defaults(func=cmd_mcp)

    p = sub.add_parser("sarif", help="export a CCE evidence record as SARIF 2.1.0")
    p.add_argument("--record", required=True, help="CCE evidence record JSON file")
    p.add_argument("--out", help="write SARIF 2.1.0 JSON to this path")
    p.set_defaults(func=cmd_sarif)

    p = sub.add_parser("extract-fhir", help="extract a CCE case from a synthetic FHIR R4 Bundle")
    p.add_argument("--bundle", required=True, help="FHIR R4 Bundle JSON file")
    p.add_argument("--rule", required=True, help="target CCE rule_id")
    p.add_argument("--reference-date", help="ISO date (YYYY-MM-DD) for age_years calculation")
    p.add_argument("--out", help="write extracted case JSON to this path")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_extract_fhir)

    p = sub.add_parser("diff-rules", help="compare a baseline rules/manifest.json against the current rule core")
    p.add_argument("--baseline", required=True, help="baseline rules/manifest.json file")
    p.add_argument("--tokens", help="optional newline-delimited or JSON file of cce1_ replay tokens to verify")
    p.add_argument("--fail-on-rotation", action="store_true", help="exit 1 if any rule digest rotated, rule was removed, or token failed replay")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_diff_rules)

    p = sub.add_parser("version", help="print versions and toolchain digest")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_version)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
