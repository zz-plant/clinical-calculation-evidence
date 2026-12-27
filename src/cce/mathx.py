"""High-precision decimal math with a single final rounding step."""

from __future__ import annotations

from decimal import (
    ROUND_CEILING,
    ROUND_DOWN,
    ROUND_FLOOR,
    ROUND_HALF_DOWN,
    ROUND_HALF_EVEN,
    ROUND_HALF_UP,
    ROUND_UP,
    Decimal,
    localcontext,
)

# Transcendental functions are evaluated at 50 significant digits and rounded
# once at the rule's declared precision. Inputs are exact decimals.
WORK_PRECISION = 50

ROUNDING_MODES = {
    "half_even": ROUND_HALF_EVEN,
    "half_away_from_zero": ROUND_HALF_UP,
    "half_toward_zero": ROUND_HALF_DOWN,
    "toward_zero": ROUND_DOWN,
    "away_from_zero": ROUND_UP,
    "ceiling": ROUND_CEILING,
    "floor": ROUND_FLOOR,
}


def parse_decimal(value: object) -> Decimal:
    """Parse an exact decimal from a string/int (never a float)."""
    if isinstance(value, bool):
        raise ValueError("boolean is not a decimal")
    if isinstance(value, int):
        return Decimal(value)
    if isinstance(value, str):
        text = value.strip()
        if not text:
            raise ValueError("empty decimal")
        # Decimal accepts NaN/Infinity; CCE measurements do not.
        d = Decimal(text)
        if not d.is_finite():
            raise ValueError("non-finite decimal")
        return d
    raise ValueError(f"unsupported decimal value type: {type(value).__name__}")


def sqrt(x: Decimal) -> Decimal:
    if x < 0:
        raise ValueError("sqrt of negative value")
    with localcontext() as ctx:
        ctx.prec = WORK_PRECISION
        return x.sqrt()


def power(x: Decimal, y: Decimal) -> Decimal:
    """x ** y for positive x, computed at WORK_PRECISION."""
    if x <= 0:
        if y == 0:
            return Decimal(1)
        raise ValueError("power base must be positive")
    with localcontext() as ctx:
        ctx.prec = WORK_PRECISION
        return (y * x.ln()).exp()


def cbrt(x: Decimal) -> Decimal:
    """Cube root of positive x, computed at WORK_PRECISION."""
    if x <= 0:
        if x == 0:
            return Decimal(0)
        raise ValueError("cbrt of negative value")
    with localcontext() as ctx:
        ctx.prec = WORK_PRECISION
        return (x.ln() / Decimal(3)).exp()


def round_decimal(x: Decimal, places: int, mode: str) -> Decimal:
    if mode not in ROUNDING_MODES:
        raise ValueError(f"unknown rounding mode: {mode!r}")
    quantum = Decimal(1).scaleb(-places)
    with localcontext() as ctx:
        ctx.prec = WORK_PRECISION
        rounded = x.quantize(quantum, rounding=ROUNDING_MODES[mode])
    if rounded == 0:
        # Avoid "-0.0" in canonical string output.
        rounded = abs(rounded)
    return rounded


def format_fixed(x: Decimal, places: int) -> str:
    return format(x, f".{places}f")
