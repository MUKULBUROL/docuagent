"""Arithmetic that the model cannot get wrong by rounding in its head."""

import ast
import math

from ..errors import ToolError
from .base import Tool

MAX_EXPRESSION_CHARS = 200
MAX_EXPONENT = 64

_BINARY_OPS = (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow)
_UNARY_OPS = (ast.UAdd, ast.USub)


class CalculatorTool(Tool):
    """Evaluates one arithmetic expression.

    Parsed with ast and walked against a whitelist of node types, so there is no
    eval() and no way to reach a name, a call or an attribute. Anything outside
    arithmetic is refused with an error the model can read.
    """

    name = "calculator"
    description = (
        "Evaluate one arithmetic expression exactly. Use this for percentages, totals, "
        "differences and any other number the answer depends on. Supports + - * / // % ** "
        "and parentheses. No variables, no functions, no units."
    )
    parameters = {
        "type": "object",
        "properties": {
            "expression": {
                "type": "string",
                "description": "An arithmetic expression, for example '0.18 * 240'.",
            }
        },
        "required": ["expression"],
    }

    def run(self, expression):
        if not isinstance(expression, str) or not expression.strip():
            raise ToolError("calculator: expression must be a non-empty string")
        if len(expression) > MAX_EXPRESSION_CHARS:
            raise ToolError(
                f"calculator: expression is longer than {MAX_EXPRESSION_CHARS} characters"
            )
        try:
            tree = ast.parse(expression, mode="eval")
        except SyntaxError as exc:
            raise ToolError(f"calculator: could not parse the expression: {exc.msg}") from exc
        value = self._evaluate(tree.body)
        if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
            raise ToolError("calculator: the result is not a finite number")
        if isinstance(value, float) and value.is_integer() and abs(value) < 1e15:
            value = int(value)
        return {"expression": expression, "value": value}

    def _evaluate(self, node):
        if isinstance(node, ast.Constant):
            value = node.value
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ToolError("calculator: only numbers are allowed in an expression")
            return value
        if isinstance(node, ast.BinOp):
            if not isinstance(node.op, _BINARY_OPS):
                raise ToolError(
                    f"calculator: the operator {type(node.op).__name__} is not allowed"
                )
            return self._apply(node.op, self._evaluate(node.left), self._evaluate(node.right))
        if isinstance(node, ast.UnaryOp):
            if not isinstance(node.op, _UNARY_OPS):
                raise ToolError(
                    f"calculator: the operator {type(node.op).__name__} is not allowed"
                )
            operand = self._evaluate(node.operand)
            return +operand if isinstance(node.op, ast.UAdd) else -operand
        raise ToolError(
            f"calculator: {type(node).__name__} is not allowed; this tool only does arithmetic"
        )

    def _apply(self, op, left, right):
        try:
            if isinstance(op, ast.Add):
                return left + right
            if isinstance(op, ast.Sub):
                return left - right
            if isinstance(op, ast.Mult):
                return left * right
            if isinstance(op, ast.Div):
                if right == 0:
                    raise ToolError("calculator: division by zero")
                return left / right
            if isinstance(op, ast.FloorDiv):
                if right == 0:
                    raise ToolError("calculator: division by zero")
                return left // right
            if isinstance(op, ast.Mod):
                if right == 0:
                    raise ToolError("calculator: modulo by zero")
                return left % right
            if isinstance(op, ast.Pow):
                if abs(right) > MAX_EXPONENT:
                    raise ToolError(
                        f"calculator: an exponent above {MAX_EXPONENT} is refused"
                    )
                result = left ** right
                if isinstance(result, complex):
                    raise ToolError("calculator: the result is not a real number")
                return result
        except ZeroDivisionError as exc:
            raise ToolError("calculator: division by zero") from exc
        except OverflowError as exc:
            raise ToolError("calculator: the result is too large to compute") from exc
        raise ToolError(f"calculator: the operator {type(op).__name__} is not allowed")
