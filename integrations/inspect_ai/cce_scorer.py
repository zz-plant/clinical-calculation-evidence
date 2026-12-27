"""Compatibility re-export of the CCE Inspect AI scorer.

The canonical packaged implementation lives in ``cce.inspect_scorer`` and is
registered with Inspect AI via ``cce._registry``.
"""

from cce.inspect_scorer import (
    _HAS_INSPECT,
    build_prompt,
    parse_candidate_json,
    score_calculation,
    score_model_text,
)

if _HAS_INSPECT:
    from cce.inspect_scorer import cce_scorer

__all__ = [
    "_HAS_INSPECT",
    "build_prompt",
    "parse_candidate_json",
    "score_calculation",
    "score_model_text",
    *(["cce_scorer"] if _HAS_INSPECT else []),
]
