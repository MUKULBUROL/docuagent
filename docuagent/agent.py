"""The loop: ask the model, run the tools it asks for, feed the results back."""

import json

from .transcript import Answer, Step, ToolResult

DEFAULT_MAX_STEPS = 6


def parts_from_turn(turn):
    """A model turn as Gemini content parts."""
    parts = []
    if turn.text:
        parts.append({"text": turn.text})
    for call in turn.tool_calls:
        parts.append({"functionCall": {"name": call.name, "args": call.args}})
    return parts


def citations_from(name, outcome):
    """The document ids a search returned, so the answer can name its sources."""
    if name != "search_documents" or not outcome.get("ok"):
        return []
    results = (outcome.get("result") or {}).get("results") or []
    return [item["doc_id"] for item in results if item.get("doc_id")]


class Agent:
    """A small tool-using loop with a hard step limit.

    On the limit the run stops and says so: stopped_reason is "step_limit" and
    the answer text is empty. It does not invent an answer to look finished.
    """

    def __init__(self, model, registry, max_steps=DEFAULT_MAX_STEPS):
        if max_steps < 1:
            raise ValueError("max_steps must be at least 1")
        self.model = model
        self.registry = registry
        self.max_steps = max_steps

    def run(self, question):
        if not isinstance(question, str) or not question.strip():
            raise ValueError("question must be a non-empty string")
        contents = [{"role": "user", "parts": [{"text": question}]}]
        steps = []
        citations = []
        for index in range(self.max_steps):
            turn = self.model.turn(contents, self.registry.specs())
            step = Step(index=index, turn=turn)
            steps.append(step)
            if not turn.tool_calls:
                return Answer(
                    question=question,
                    text=turn.text,
                    steps=steps,
                    citations=list(dict.fromkeys(citations)),
                    stopped_reason="final_answer",
                )
            contents.append({"role": "model", "parts": parts_from_turn(turn)})
            response_parts = []
            for call in turn.tool_calls:
                outcome = self.registry.execute(call.name, call.args)
                payload = outcome["result"] if outcome.get("ok") else {"error": outcome.get("error")}
                step.results.append(
                    ToolResult(name=call.name, ok=bool(outcome.get("ok")), payload=payload)
                )
                response_parts.append(
                    {"functionResponse": {"name": call.name, "response": outcome}}
                )
                citations.extend(citations_from(call.name, outcome))
            contents.append({"role": "user", "parts": response_parts})
        return Answer(
            question=question,
            text="",
            steps=steps,
            citations=list(dict.fromkeys(citations)),
            stopped_reason="step_limit",
        )


def render_trace(answer):
    """A readable trace of every step, for --show-trace and for a demo."""
    lines = []
    for step in answer.steps:
        lines.append(f"step {step.index + 1}:")
        if step.turn.text:
            lines.append(f"  model: {step.turn.text}")
        for call in step.turn.tool_calls:
            lines.append(f"  call: {call.name}({json.dumps(call.args, sort_keys=True)})")
        for result in step.results:
            status = "ok" if result.ok else "error"
            preview = json.dumps(result.payload, ensure_ascii=False)
            if len(preview) > 200:
                preview = preview[:197] + "..."
            lines.append(f"  {status}: {preview}")
    lines.append(f"stopped: {answer.stopped_reason}")
    if answer.citations:
        lines.append("documents used: " + ", ".join(answer.citations))
    return "\n".join(lines)
