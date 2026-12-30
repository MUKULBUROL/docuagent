"""Unit conversion with an explicit table, so the factors are auditable."""

from ..errors import ToolError
from .base import Tool

# Each family maps a unit to how many base units it holds.
LENGTH = {
    "m": 1.0,
    "km": 1000.0,
    "cm": 0.01,
    "mm": 0.001,
    "mi": 1609.344,
    "ft": 0.3048,
    "in": 0.0254,
    "yd": 0.9144,
    "nmi": 1852.0,
}

MASS = {
    "kg": 1.0,
    "g": 0.001,
    "mg": 0.000001,
    "t": 1000.0,
    "lb": 0.45359237,
    "oz": 0.028349523125,
}

DATA = {
    "byte": 1.0,
    "kb": 1000.0,
    "mb": 1000000.0,
    "gb": 1000000000.0,
    "tb": 1000000000000.0,
    "kib": 1024.0,
    "mib": 1048576.0,
    "gib": 1073741824.0,
}

TIME = {
    "s": 1.0,
    "ms": 0.001,
    "min": 60.0,
    "h": 3600.0,
    "day": 86400.0,
    "week": 604800.0,
}

FAMILIES = {"length": LENGTH, "mass": MASS, "data": DATA, "time": TIME}
TEMPERATURE = frozenset({"c", "f", "k"})

ALIASES = {
    "meter": "m",
    "meters": "m",
    "metre": "m",
    "metres": "m",
    "kilometer": "km",
    "kilometers": "km",
    "kilometre": "km",
    "kilometres": "km",
    "centimeter": "cm",
    "centimeters": "cm",
    "millimeter": "mm",
    "millimeters": "mm",
    "mile": "mi",
    "miles": "mi",
    "foot": "ft",
    "feet": "ft",
    "inch": "in",
    "inches": "in",
    "yard": "yd",
    "yards": "yd",
    "kilogram": "kg",
    "kilograms": "kg",
    "kilo": "kg",
    "gram": "g",
    "grams": "g",
    "milligram": "mg",
    "milligrams": "mg",
    "tonne": "t",
    "tonnes": "t",
    "pound": "lb",
    "pounds": "lb",
    "lbs": "lb",
    "ounce": "oz",
    "ounces": "oz",
    "bytes": "byte",
    "kilobyte": "kb",
    "kilobytes": "kb",
    "megabyte": "mb",
    "megabytes": "mb",
    "gigabyte": "gb",
    "gigabytes": "gb",
    "terabyte": "tb",
    "terabytes": "tb",
    "second": "s",
    "seconds": "s",
    "sec": "s",
    "secs": "s",
    "millisecond": "ms",
    "milliseconds": "ms",
    "minute": "min",
    "minutes": "min",
    "mins": "min",
    "hour": "h",
    "hours": "h",
    "hrs": "h",
    "days": "day",
    "weeks": "week",
    "celsius": "c",
    "centigrade": "c",
    "fahrenheit": "f",
    "kelvin": "k",
}


def normalise(unit):
    if not isinstance(unit, str) or not unit.strip():
        raise ToolError("convert_units: unit names must be non-empty strings")
    key = unit.strip().lower().replace("°", "").replace(" ", "")
    return ALIASES.get(key, key)


def family_of(unit):
    for family, table in FAMILIES.items():
        if unit in table:
            return family
    return None


def known_units():
    units = set(TEMPERATURE)
    for table in FAMILIES.values():
        units.update(table)
    return ", ".join(sorted(units))


def _to_celsius(value, unit):
    if unit == "c":
        return value
    if unit == "f":
        return (value - 32.0) * 5.0 / 9.0
    return value - 273.15


def _from_celsius(value, unit):
    if unit == "c":
        return value
    if unit == "f":
        return value * 9.0 / 5.0 + 32.0
    return value + 273.15


def _round(value):
    rounded = round(value, 10)
    if rounded == int(rounded) and abs(rounded) < 1e15:
        return float(int(rounded))
    return rounded


class UnitConverterTool(Tool):
    """Converts a value between units of length, mass, data size, time or temperature."""

    name = "convert_units"
    description = (
        "Convert a value between units of length, mass, data size, time or temperature. "
        "Use this whenever the answer needs a different unit from the one in the documents. "
        "Example: value=180, from_unit='day', to_unit='hour'."
    )
    parameters = {
        "type": "object",
        "properties": {
            "value": {"type": "number", "description": "The number to convert."},
            "from_unit": {"type": "string", "description": "The unit the value is in, such as 'm/s'."},
            "to_unit": {"type": "string", "description": "The unit wanted, such as 'km/h'."},
        },
        "required": ["value", "from_unit", "to_unit"],
    }

    def run(self, value, from_unit, to_unit):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ToolError("convert_units: value must be a number")
        source = normalise(from_unit)
        target = normalise(to_unit)

        if source in TEMPERATURE or target in TEMPERATURE:
            if source not in TEMPERATURE or target not in TEMPERATURE:
                other = target if source in TEMPERATURE else source
                raise ToolError(
                    f"convert_units: temperature and {other} do not convert into each other"
                )
            celsius = _to_celsius(float(value), source)
            return {
                "value": _round(_from_celsius(celsius, target)),
                "from_unit": source,
                "to_unit": target,
                "family": "temperature",
            }

        source_family = family_of(source)
        if source_family is None:
            raise ToolError(
                f"convert_units: unknown unit '{from_unit}'. Known units: {known_units()}"
            )
        target_family = family_of(target)
        if target_family is None:
            raise ToolError(
                f"convert_units: unknown unit '{to_unit}'. Known units: {known_units()}"
            )
        if source_family != target_family:
            raise ToolError(
                f"convert_units: '{from_unit}' measures {source_family} and '{to_unit}' measures "
                f"{target_family}; they do not convert"
            )

        base = float(value) * FAMILIES[source_family][source]
        return {
            "value": _round(base / FAMILIES[target_family][target]),
            "from_unit": source,
            "to_unit": target,
            "family": source_family,
        }
