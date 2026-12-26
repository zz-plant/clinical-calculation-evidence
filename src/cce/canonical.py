"""Canonical JSON and full 256-bit digests.

CCE hashes a deliberately restricted JSON profile:

* UTF-8, object keys sorted lexicographically, no insignificant whitespace.
* Strings and integers only inside hashed artifacts; numeric measurements are
  carried as decimal strings, so float formatting rules never enter a digest.
* ``ensure_ascii=False``; callers encode to UTF-8 before hashing.

This profile is a subset of RFC 8785 (JCS) for the value types CCE hashes.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any


def canonical_json(obj: Any) -> str:
    """Return canonical JSON text for *obj*."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def digest_bytes(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def digest_text(text: str) -> str:
    return digest_bytes(text.encode("utf-8"))


def digest_obj(obj: Any) -> str:
    """Full 256-bit SHA-256 digest of the canonical JSON form of *obj*."""
    return digest_text(canonical_json(obj))
