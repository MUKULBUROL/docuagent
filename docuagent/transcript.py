"""The data the agent passes around: model turns, tool results, final answers."""

from dataclasses import dataclass, field


@dataclass
class ToolCall:
    """One function call the model asked for."""

    name: str
    args: dict

    @classmethod
    def from_dict(cls, data):
        return cls(name=data["name"], args=dict(data.get("args") or {}))

    def to_dict(self):
        return {"name": self.name, "args": self.args}


@dataclass
class ToolResult:
    """What a tool gave back, or the error it refused with."""

    name: str
    ok: bool
    payload: dict


@dataclass
class ModelTurn:
    """One model turn: some text, some tool calls, or both."""

    text: str = ""
    tool_calls: list = field(default_factory=list)

    @classmethod
    def from_dict(cls, data):
        return cls(
            text=data.get("text") or "",
            tool_calls=[ToolCall.from_dict(c) for c in data.get("tool_calls") or []],
        )

    def to_dict(self):
        return {"text": self.text, "tool_calls": [c.to_dict() for c in self.tool_calls]}


@dataclass
class Step:
    """One pass of the loop: the turn, plus the results of the tools it called."""

    index: int
    turn: ModelTurn
    results: list = field(default_factory=list)


@dataclass
class Answer:
    """The end of a run.

    stopped_reason is "final_answer" when the model answered, and
    "step_limit" when it used up its turns without one.
    """

    question: str
    text: str
    steps: list = field(default_factory=list)
    citations: list = field(default_factory=list)
    stopped_reason: str = "final_answer"

    @property
    def tool_calls(self):
        """Every tool name called during the run, in order."""
        return [call.name for step in self.steps for call in step.turn.tool_calls]

    def recorded_turns(self):
        """The model turns only, in the shape a replay file wants."""
        return [step.turn.to_dict() for step in self.steps]
