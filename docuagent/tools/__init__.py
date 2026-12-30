"""The three tools this agent has, and the registry that holds them."""

from .base import Tool, ToolRegistry, ToolSpec
from .calculator import CalculatorTool
from .documents import SearchDocumentsTool
from .units import UnitConverterTool

__all__ = [
    "Tool",
    "ToolRegistry",
    "ToolSpec",
    "CalculatorTool",
    "SearchDocumentsTool",
    "UnitConverterTool",
    "build_registry",
]


def build_registry(index, default_top_k=3):
    """The agent's tools: document search, a safe calculator, a unit converter."""
    return ToolRegistry(
        [
            SearchDocumentsTool(index, default_top_k=default_top_k),
            CalculatorTool(),
            UnitConverterTool(),
        ]
    )
