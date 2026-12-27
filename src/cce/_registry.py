"""Inspect AI entry-point registry for clinical-calculation-evidence.

Loaded automatically by Inspect AI via ``[project.entry-points.inspect_ai]``
in ``pyproject.toml`` so ``cce_scorer`` can be invoked from the CLI or Python
without manual sys.path wiring.
"""

from __future__ import annotations

from cce.inspect_scorer import _HAS_INSPECT

if _HAS_INSPECT:
    from cce.inspect_scorer import cce_scorer

    __all__ = ["cce_scorer"]
else:  # pragma: no cover - exercised only when inspect-ai is absent
    __all__ = []
