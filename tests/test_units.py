"""The unit converter: the factors, the aliases, and the refusals."""

import unittest

from docuagent.errors import ToolError
from docuagent.tools import UnitConverterTool


class UnitConverterTests(unittest.TestCase):
    def setUp(self):
        self.converter = UnitConverterTool()

    def convert(self, value, source, target):
        return self.converter.run(value, source, target)["value"]

    def test_metres_to_kilometres(self):
        self.assertAlmostEqual(self.convert(1500, "m", "km"), 1.5)

    def test_kilometres_to_miles(self):
        self.assertAlmostEqual(self.convert(10, "km", "mi"), 6.2137119224, places=6)

    def test_kilograms_to_pounds(self):
        self.assertAlmostEqual(self.convert(1, "kg", "lb"), 2.2046226218, places=6)

    def test_megabytes_to_gigabytes_uses_powers_of_1000(self):
        self.assertAlmostEqual(self.convert(2500, "mb", "gb"), 2.5)

    def test_mebibytes_to_gibibytes_uses_powers_of_1024(self):
        self.assertAlmostEqual(self.convert(2048, "mib", "gib"), 2.0)

    def test_hours_to_days(self):
        self.assertAlmostEqual(self.convert(36, "hour", "day"), 1.5)

    def test_celsius_to_fahrenheit(self):
        self.assertAlmostEqual(self.convert(100, "c", "f"), 212.0)

    def test_fahrenheit_to_kelvin(self):
        self.assertAlmostEqual(self.convert(32, "f", "k"), 273.15, places=6)

    def test_unit_aliases_and_spelling(self):
        self.assertAlmostEqual(self.convert(3, "metres", "feet"), 9.842519685, places=6)
        self.assertAlmostEqual(self.convert(2, "lbs", "kg"), 0.90718474, places=6)
        self.assertAlmostEqual(self.convert(90, "mins", "h"), 1.5)

    def test_unknown_unit_is_refused(self):
        with self.assertRaises(ToolError) as caught:
            self.converter.run(12, "furlong", "m")
        self.assertIn("unknown unit", str(caught.exception))

    def test_units_of_different_families_are_refused(self):
        with self.assertRaises(ToolError) as caught:
            self.converter.run(1, "kg", "km")
        self.assertIn("do not convert", str(caught.exception))

    def test_bad_values_are_refused(self):
        for value in ("10", None, True):
            with self.subTest(value=value):
                with self.assertRaises(ToolError):
                    self.converter.run(value, "m", "km")


if __name__ == "__main__":
    unittest.main()
