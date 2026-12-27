"""Version constants and a deterministic digest of the reference implementation."""

from __future__ import annotations

import hashlib
from importlib.metadata import PackageNotFoundError, version as package_version
from pathlib import Path


def _version() -> str:
    try:
        return package_version("clinical-calculation-evidence")
    except PackageNotFoundError:  # running from a source tree without install metadata
        return "0.1.0"


VERSION = _version()
SCHEMA_VERSION = "cce/0.1"

# Files that define checker behaviour. Their contents, not timestamps or
# environment, produce the toolchain digest carried in every verdict.
_CORE_FILES = (
    "canonical.py",
    "units.py",
    "mathx.py",
    "rules.py",
    "engine.py",
    "fuzz.py",
    "provenance.py",
)


def _compute_toolchain_digest() -> str:
    package_dir = Path(__file__).resolve().parent
    h = hashlib.sha256()
    h.update(b"cce-reference-toolchain-v1\n")
    for name in sorted(_CORE_FILES):
        data = (package_dir / name).read_bytes()
        h.update(name.encode("utf-8"))
        h.update(b"\0")
        h.update(hashlib.sha256(data).digest())
    return "sha256:" + h.hexdigest()


TOOLCHAIN_DIGEST = _compute_toolchain_digest()
