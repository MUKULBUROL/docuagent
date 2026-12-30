"""Tool plumbing: the spec the model sees, and the call that runs it."""

from dataclasses import dataclass

from ..errors import ToolError


@dataclass(frozen=True)
class ToolSpec:
    """What the model is told about a tool."""

    name: str
    description: str
    parameters: dict


class Tool:
    """One callable the model may use."""

    name = ""
    description = ""
    parameters = {"type": "object", "properties": {}, "required": []}

    def spec(self):
        return ToolSpec(name=self.name, description=self.description, parameters=self.parameters)

    def run(self, **kwargs):
        raise NotImplementedError

    def call(self, arguments):
        """Check the arguments against the declared schema, then run the tool."""
        args = dict(arguments or {})
        allowed = set((self.parameters.get("properties") or {}).keys())
        unexpected = sorted(set(args) - allowed)
        if unexpected:
            raise ToolError(
                f"{self.name}: unexpected argument(s): {', '.join(unexpected)}. "
                f"Allowed: {', '.join(sorted(allowed))}"
            )
        missing = [key for key in self.parameters.get("required") or [] if key not in args]
        if missing:
            raise ToolError(f"{self.name}: missing required argument(s): {', '.join(missing)}")
        return self.run(**args)


class ToolRegistry:
    """The tools this agent has, and the one way to run them.

    execute() never raises: a bad call comes back as {"ok": False, "error": ...}
    so the model can read the error and fix itself. A crash in tool code is
    caught for the same reason: one broken tool must not end the run.
    """

    def __init__(self, tools):
        self._tools = {}
        for tool in tools:
            if tool.name in self._tools:
                raise ValueError(f"duplicate tool name: {tool.name}")
            self._tools[tool.name] = tool

    def names(self):
        return sorted(self._tools)

    def get(self, name):
        return self._tools.get(name)

    def specs(self):
        return [
            {"name": tool.name, "description": tool.description, "parameters": tool.parameters}
            for tool in self._tools.values()
        ]

    def execute(self, name, arguments):
        tool = self._tools.get(name)
        if tool is None:
            return {
                "ok": False,
                "error": f"unknown tool: {name}",
                "available_tools": self.names(),
            }
        try:
            result = tool.call(arguments)
        except ToolError as exc:
            return {"ok": False, "error": str(exc)}
        except Exception as exc:  # noqa: BLE001 - a tool bug is data for the model
            return {"ok": False, "error": f"{name} crashed: {type(exc).__name__}: {exc}"}
        return {"ok": True, "result": result}
