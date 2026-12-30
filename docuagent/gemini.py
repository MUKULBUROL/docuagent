"""Talking to Gemini, and replaying a scripted run with no key and no network.

The live client posts to the generateContent REST endpoint with urllib, so the
project needs no SDK and no third-party dependency at all.
"""

import json
import os
import urllib.error
import urllib.request

from .errors import ModelError
from .transcript import ModelTurn, ToolCall

API_ROOT = "https://generativelanguage.googleapis.com/v1beta/models"
DEFAULT_MODEL = "gemini-2.0-flash"

SYSTEM_INSTRUCTION = """You answer questions about a folder of local documents.

Rules:
1. Call search_documents before answering any question about the documents, and cite the
   chunk ids you used, for example (halo-3-manual#2).
2. Use the calculator for arithmetic and convert_units for unit conversions. Do not do either
   in your head.
3. If the documents do not contain the answer, say so plainly. Do not guess.
4. Never claim to have used a tool you did not call.
"""


class GeminiModel:
    """The live model. One turn in, one turn out."""

    def __init__(self, api_key=None, model=DEFAULT_MODEL, timeout=60):
        key = api_key or os.environ.get("GEMINI_API_KEY")
        if not key:
            raise ModelError(
                "no Gemini API key: set GEMINI_API_KEY (see .env.example) or pass --api-key"
            )
        self._api_key = key
        self.model = model or os.environ.get("DOCUAGENT_MODEL") or DEFAULT_MODEL
        self.timeout = timeout
        self.turn_count = 0

    def turn(self, contents, tool_specs):
        body = {
            "systemInstruction": {"parts": [{"text": SYSTEM_INSTRUCTION}]},
            "contents": contents,
            "generationConfig": {"temperature": 0.0},
        }
        if tool_specs:
            body["tools"] = [{"functionDeclarations": tool_specs}]
        url = f"{API_ROOT}/{self.model}:generateContent"
        request = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json", "x-goog-api-key": self._api_key},
            method="POST",
        )
        self.turn_count += 1
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:400]
            raise ModelError(f"Gemini returned HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise ModelError(f"could not reach Gemini: {exc.reason}") from exc
        except json.JSONDecodeError as exc:
            raise ModelError(f"Gemini returned a body that is not JSON: {exc}") from exc
        return self.parse_response(payload)

    @staticmethod
    def parse_response(payload):
        """Turn one generateContent response into a ModelTurn."""
        candidates = payload.get("candidates") or []
        if not candidates:
            feedback = payload.get("promptFeedback") or {}
            reason = feedback.get("blockReason") or "no reason given"
            raise ModelError(f"Gemini returned no candidates ({reason})")
        parts = ((candidates[0].get("content") or {}).get("parts")) or []
        texts = []
        calls = []
        for part in parts:
            if "text" in part:
                texts.append(part["text"])
            elif "functionCall" in part:
                call = part["functionCall"] or {}
                calls.append(ToolCall(name=call.get("name", ""), args=dict(call.get("args") or {})))
        return ModelTurn(text="".join(texts).strip(), tool_calls=calls)


class ReplayModel:
    """Replays scripted model turns, so the loop runs with no key and no network.

    Only the model's decisions are scripted. The tools it asks for really run,
    against the real corpus, so a replayed trace is a real trace of the tools.
    """

    def __init__(self, turns, model="replay"):
        self._turns = [
            turn if isinstance(turn, ModelTurn) else ModelTurn.from_dict(turn) for turn in turns
        ]
        if not self._turns:
            raise ModelError("a replay needs at least one turn")
        self.model = model
        self._cursor = 0

    @classmethod
    def from_file(cls, path):
        try:
            with open(path, encoding="utf-8") as handle:
                data = json.load(handle)
        except FileNotFoundError as exc:
            raise ModelError(f"replay file not found: {path}") from exc
        except json.JSONDecodeError as exc:
            raise ModelError(f"replay file is not valid JSON: {path} ({exc})") from exc
        turns = data.get("turns") or []
        if not turns:
            raise ModelError(f"replay file has no turns: {path}")
        return cls(turns, model=data.get("model") or "replay")

    @property
    def remaining(self):
        return len(self._turns) - self._cursor

    def turn(self, contents, tool_specs):
        if self._cursor >= len(self._turns):
            raise ModelError(
                f"the replay script ran out after {self._cursor} turns; "
                "the loop asked for one more"
            )
        turn = self._turns[self._cursor]
        self._cursor += 1
        return turn
