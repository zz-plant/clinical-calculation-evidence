#!/usr/bin/env python3
"""Fail on disallowed or unknown dependency licenses in the active environment."""
from __future__ import annotations

import importlib.metadata as md
import re
import sys
from pathlib import Path

ALLOWED_TOKENS = {
    "MIT",
    "MIT-0",
    "Apache-2.0",
    "BSD",
    "BSD-2-Clause",
    "BSD-3-Clause",
    "0BSD",
    "ISC",
    "MPL-2.0",
    "PSF-2.0",
    "Python-2.0",
    "CNRI-Python",
    "Zlib",
    "CC0-1.0",
    "Unlicense",
    "BlueOak-1.0.0",
    "Dual License",
}
ALLOWED_CLASSIFIER = re.compile(
    r"License :: OSI Approved :: (MIT License|Apache Software License|BSD License|ISC License|"
    r"Mozilla Public License 2\.0 \(MPL 2\.0\)|Python Software Foundation License)",
    re.I,
)
DENIED = re.compile(r"\b(AGPL|GPL-[23]|LGPL|SSPL|BUSL)\b|UNLICENSED", re.I)
TOKEN_SPLIT = re.compile(r"\s+(?:AND|OR|WITH)\s+|[()]")


def expression_allowed(expr: str) -> bool:
    tokens = [t.strip() for t in TOKEN_SPLIT.split(expr) if t.strip()]
    if not tokens:
        return False
    return all(token in ALLOWED_TOKENS for token in tokens)



def classify_text(text: str) -> str | None:
    upper = text[:4000].upper()
    if "GNU AFFERO GENERAL PUBLIC LICENSE" in upper:
        return "AGPL"
    if "GNU GENERAL PUBLIC LICENSE" in upper:
        return "GPL"
    if "APACHE LICENSE" in upper and "VERSION 2.0" in upper:
        return "Apache-2.0"
    if "MIT LICENSE" in upper or "PERMISSION IS HEREBY GRANTED, FREE OF CHARGE" in upper:
        return "MIT"
    if "REDISTRIBUTION AND USE IN SOURCE AND BINARY FORMS" in upper:
        return "BSD-3-Clause"
    return None


def license_file_label(dist: md.Distribution) -> str | None:
    for f in dist.files or []:
        text_path = str(f).lower()
        if "licen" not in text_path and "copying" not in text_path:
            continue
        try:
            content = Path(dist.locate_file(f)).read_text(errors="ignore")[:4000]
        except OSError:
            continue
        label = classify_text(content)
        if label:
            return label
    return None


def main() -> int:
    seen: dict[str, int] = {}
    bad: list[tuple[str, str]] = []
    for dist in md.distributions():
        name = dist.metadata.get("Name") or "unknown"
        raw = (dist.metadata.get("License") or "").strip()
        expr = (dist.metadata.get("License-Expression") or "").strip()
        classifiers = dist.metadata.get_all("Classifier") or []
        if expr:
            label = expr
        elif raw:
            label = classify_text(raw) or raw.splitlines()[0].strip()
        else:
            label = license_file_label(dist) or "classifier-only"
        seen[label] = seen.get(label, 0) + 1
        denied = bool(DENIED.search(expr) or DENIED.search(raw) or DENIED.search(" ".join(classifiers)) or DENIED.search(label))
        allowed = expression_allowed(label) if expr else bool(
            ALLOWED_CLASSIFIER.search(" ".join(classifiers))
            or expression_allowed(label)
        )
        if denied or not allowed:
            detail = expr or classify_text(raw) or raw[:80] or "; ".join(c for c in classifiers if "License" in c)[:80] or label
            bad.append((name, detail))
    for label, count in sorted(seen.items()):
        print(f"{count:3d}  {label[:100]}")
    if bad:
        print("\nDisallowed or unknown dependency licenses:", file=sys.stderr)
        for name, detail in bad:
            print(f"  - {name}: {detail}", file=sys.stderr)
        return 1
    print("licenses ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
