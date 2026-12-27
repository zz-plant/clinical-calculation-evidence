#!/usr/bin/env python3
"""Cross-repo contract check against tear-health. Skipped when the sibling is absent."""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
candidates = [
    os.environ.get("TEAR_HEALTH_REPO"),
    str(ROOT.parent / "tear-health"),
    str(ROOT / "vendor" / "tear-health"),
]
tear = next((Path(p) for p in candidates if p and (Path(p) / "conformance" / "cases.json").exists()), None)
if tear is None:
    print("contract: tear-health sibling checkout not found; skipping")
    raise SystemExit(0)

failures: list[str] = []


def check(cond: bool, msg: str) -> None:
    if cond:
        print(f"ok   {msg}")
    else:
        print(f"FAIL {msg}", file=sys.stderr)
        failures.append(msg)


cases = json.loads((tear / "conformance" / "cases.json").read_text())
ids = [c["id"] for c in cases["invariants"]]
check(ids == [f"HC-{i:02d}" for i in range(1, 11)], "tear-health conformance covers HC-01..HC-10")
check((tear / "package.json").exists(), "tear-health package.json present")
pkg = json.loads((tear / "package.json").read_text())
check(pkg.get("name") == "tear-health", "tear-health package name matches")
check("zz-plant/clinical-calculation-evidence" in (tear / "README.md").read_text(), "tear-health README references CCE")

digest = re.compile(r"^sha256:[0-9a-f]{64}$")
for receipt_path in sorted((tear / "benchmarks").glob("*.receipt.json")):
    receipt = json.loads(receipt_path.read_text())
    check(bool(digest.match(receipt.get("sealSha256", ""))), f"tear-health receipt digest format: {receipt_path.name}")
    check(
        bool(receipt.get("bundleHashes")) and all(digest.match(v) for v in receipt["bundleHashes"].values()),
        f"tear-health bundle hash format: {receipt_path.name}",
    )

check("tear-health" in (ROOT / "README.md").read_text(), "CCE README references tear-health")
if failures:
    print(f"\n{failures.__len__()} cross-repo contract failure(s)", file=sys.stderr)
    raise SystemExit(1)
print(f"\ncross-repo contract ok ({tear})")
