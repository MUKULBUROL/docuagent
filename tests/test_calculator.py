"""The calculator tool: arithmetic works, and everything else is refused."""

import unittest

from docuagent.errors import ToolError
from docuagent.tools import CalculatorTool


class CalculatorTests(unittest.TestCase):
    def setUp(self):
        self.calculator = CalculatorTool()

    def value(self, expression):
        return self.calculator.run(expression)["value"]

    def test_addition(self):
        self.assertEqual(self.value("2 + 3"), 5)

    def test_operator_precedence(self):
        self.assertEqual(self.value("2 + 3 * 4"), 14)

    def test_parentheses(self):
        self.assertEqual(self.value("(2 + 3) * 4"), 20)

    def test_division_returns_a_float(self):
        self.assertAlmostEqual(self.value("7 / 2"), 3.5)

    def test_floor_division(self):
        self.assertEqual(self.value("7 // 2"), 3)

    def test_modulo(self):
        self.assertEqual(self.value("7 % 4"), 3)

    def test_power(self):
        self.assertEqual(self.value("2 ** 10"), 1024)

    def test_unary_minus(self):
        self.assertEqual(self.value("-(4 + 1)"), -5)

    def test_integral_float_is_reported_as_an_integer(self):
        result = self.value("0.18 * 240")
        self.assertAlmostEqual(result, 43.2)
        self.assertEqual(self.value("2.0 * 5"), 10)
        self.assertIsInstance(self.value("2.0 * 5"), int)

    def test_rejects_anything_that_is_not_arithmetic(self):
        for expression in (
            "os.system('ls')",
            "__import__('os').getcwd()",
            "abs(-3)",
            "x + 1",
            "[1, 2][0]",
        ):
            with self.subTest(expression=expression):
                with self.assertRaises(ToolError):
                    self.calculator.run(expression)

    def test_rejects_division_by_zero(self):
        for expression in ("1 / 0", "1 // 0", "1 % 0"):
            with self.subTest(expression=expression):
                with self.assertRaises(ToolError):
                    self.calculator.run(expression)

    def test_rejects_bad_input(self):
        for expression in ("", "   ", "2 +", "1" * 201, None):
            with self.subTest(expression=expression):
                with self.assertRaises(ToolError):
                    self.calculator.run(expression)


if __name__ == "__main__":
    unittest.main()
