#!/usr/bin/env python3
"""Run the shared contracts/fixtures/v1 compatibility checks."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from cce.compat import verify_fixtures  # noqa: E402


def main() -> int:
    fixtures = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "contracts" / "fixtures" / "v1"
    if not fixtures.is_dir():
        print(f"fixtures directory not found: {fixtures}", file=sys.stderr)
        return 2
    result = verify_fixtures(fixtures)
    if "--json" in sys.argv:
        print(json.dumps(result, indent=2))
    else:
        print(f"status: {result['status']} ({len(result['checks'])} checks)")
        for failure in result["failures"]:
            print(f"  - {failure}")
    return 0 if result["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
