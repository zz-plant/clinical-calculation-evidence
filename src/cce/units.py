"""A minimal, exact UCUM subset for unit validation and conversion.

This is deliberately small and honest: CCE v0 does not implement full UCUM.
It recognises the codes its rules use, checks dimensional compatibility, and
converts only with exact decimal factors. Unknown codes are rejected rather
than guessed. See ``spec/mappings.md`` for the standards mapping.

Each unit has a dimension and an exact factor to that dimension's base unit.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, localcontext


@dataclass(frozen=True)
class UnitDef:
    code: str
    dimension: str
    factor: Decimal  # value in base unit = value * factor


class UnitError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _u(code: str, dimension: str, factor: str) -> UnitDef:
    return UnitDef(code=code, dimension=dimension, factor=Decimal(factor))


UNITS: dict[str, UnitDef] = {
    # mass (base kg)
    "kg": _u("kg", "mass", "1"),
    "g": _u("g", "mass", "0.001"),
    "mg": _u("mg", "mass", "0.000001"),
    "[lb_av]": _u("[lb_av]", "mass", "0.45359237"),
    "[oz_av]": _u("[oz_av]", "mass", "0.028349523125"),
    # length (base m)
    "m": _u("m", "length", "1"),
    "cm": _u("cm", "length", "0.01"),
    "mm": _u("mm", "length", "0.001"),
    "[in_i]": _u("[in_i]", "length", "0.0254"),
    "[ft_i]": _u("[ft_i]", "length", "0.3048"),
    # time (base s)
    "s": _u("s", "time", "1"),
    "ms": _u("ms", "time", "0.001"),
    "min": _u("min", "time", "60"),
    "h": _u("h", "time", "3600"),
    # age (kept separate from time: calendar years are not an exact duration)
    "a": _u("a", "age", "1"),
    # volume (base L)
    "L": _u("L", "volume", "1"),
    "dL": _u("dL", "volume", "0.1"),
    "mL": _u("mL", "volume", "0.001"),
    # mass concentration (base kg/L)
    "mg/dL": _u("mg/dL", "mass_concentration", "0.00001"),
    "g/dL": _u("g/dL", "mass_concentration", "0.01"),
    "mg/L": _u("mg/L", "mass_concentration", "0.000001"),
    # charge concentration (base meq/L); do not convert to mmol/L
    "meq/L": _u("meq/L", "charge_concentration", "1"),
    # amount concentration (base mmol/L); kept distinct from charge concentration
    "mmol/L": _u("mmol/L", "amount_concentration", "1"),
    # pressure (base mm[Hg])
    "mm[Hg]": _u("mm[Hg]", "pressure", "1"),
    # GFR reporting unit (custom dimension)
    "mL/min/{1.73_m2}": _u("mL/min/{1.73_m2}", "gfr", "1"),
    # volume flow (base mL/min)
    "mL/min": _u("mL/min", "volume_flow", "1"),
    "L/min": _u("L/min", "volume_flow", "1000"),
    # body mass index (custom dimension)
    "kg/m2": _u("kg/m2", "bmi", "1"),
    # area (base m2)
    "m2": _u("m2", "area", "1"),
    # frequency (base /min)
    "/min": _u("/min", "frequency", "1"),
    # mass dose per body weight (base mg/kg)
    "mg/kg": _u("mg/kg", "mass_per_mass", "1"),
    "g/kg": _u("g/kg", "mass_per_mass", "1000"),
    # dimensionless
    "1": _u("1", "dimensionless", "1"),
}


def known_unit(code: str) -> bool:
    return code in UNITS


def convert(value: Decimal, from_code: str, to_code: str) -> Decimal:
    """Convert *value* between two dimensionally compatible UCUM codes.

    Raises UnitError with code ``unknown_unit`` or ``unit_mismatch``.
    """
    if from_code == to_code:
        if from_code not in UNITS:
            raise UnitError("unknown_unit", f"unknown UCUM code: {from_code!r}")
        return value
    src = UNITS.get(from_code)
    if src is None:
        raise UnitError("unknown_unit", f"unknown UCUM code: {from_code!r}")
    dst = UNITS.get(to_code)
    if dst is None:
        raise UnitError("unknown_unit", f"unknown UCUM code: {to_code!r}")
    if src.dimension != dst.dimension:
        raise UnitError(
            "unit_mismatch",
            f"cannot convert {from_code!r} ({src.dimension}) to {to_code!r} ({dst.dimension})",
        )
    with localcontext() as ctx:
        ctx.prec = 60
        return value * src.factor / dst.factor


def canonical_unit(code: str) -> str:
    """Return *code* if known; raises UnitError otherwise."""
    if code not in UNITS:
        raise UnitError("unknown_unit", f"unknown UCUM code: {code!r}")
    return code
