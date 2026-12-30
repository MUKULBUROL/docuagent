"""The loop itself: tool calls, errors fed back, citations, and the step limit."""

import unittest

from docuagent.agent import Agent
from docuagent.errors import ModelError
from docuagent.gemini import ReplayModel
from docuagent.search import SearchIndex
from docuagent.tools import build_registry
from tests.helpers import CORPUS


class AgentLoopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = SearchIndex.from_folder(CORPUS)

    def run_agent(self, turns, max_steps=6, question="What is the warranty period?"):
        registry = build_registry(self.index)
        return Agent(ReplayModel(turns), registry, max_steps=max_steps).run(question)

    def test_every_tool_call_in_a_turn_runs_and_the_answer_ends_the_run(self):
        answer = self.run_agent(
            [
                {
                    "tool_calls": [
                        {"name": "search_documents", "args": {"query": "warranty period"}},
                        {"name": "calculator", "args": {"expression": "2 * 365"}},
                    ]
                },
                {"text": "Two years, which is 730 days (warranty#0)."},
            ]
        )
        self.assertEqual(answer.stopped_reason, "final_answer")
        self.assertEqual(answer.tool_calls, ["search_documents", "calculator"])
        self.assertEqual(len(answer.steps), 2)
        self.assertIn("730 days", answer.text)
        self.assertTrue(all(result.ok for result in answer.steps[0].results))

    def test_citations_are_collected_and_deduplicated(self):
        answer = self.run_agent(
            [
                {"tool_calls": [{"name": "search_documents", "args": {"query": "warranty"}}]},
                {"tool_calls": [{"name": "search_documents", "args": {"query": "warranty cover"}}]},
                {"text": "Two years from the invoice date (warranty#0)."},
            ]
        )
        self.assertIn("warranty", answer.citations)
        self.assertEqual(len(answer.citations), len(set(answer.citations)))

    def test_an_unknown_tool_is_reported_back_and_the_loop_continues(self):
        answer = self.run_agent(
            [
                {"tool_calls": [{"name": "delete_everything", "args": {}}]},
                {"text": "I do not have that tool, so I cannot do it."},
            ]
        )
        result = answer.steps[0].results[0]
        self.assertFalse(result.ok)
        self.assertIn("unknown tool", result.payload["error"])
        self.assertEqual(answer.stopped_reason, "final_answer")

    def test_a_tool_error_is_recorded_and_the_model_can_recover(self):
        answer = self.run_agent(
            [
                {
                    "tool_calls": [
                        {"name": "convert_units", "args": {"value": 12, "from_unit": "furlong", "to_unit": "m"}}
                    ]
                },
                {"tool_calls": [{"name": "calculator", "args": {"expression": "12 * 201.168"}}]},
                {"text": "About 2414.02 metres."},
            ]
        )
        self.assertFalse(answer.steps[0].results[0].ok)
        self.assertIn("unknown unit", answer.steps[0].results[0].payload["error"])
        self.assertTrue(answer.steps[1].results[0].ok)
        self.assertIn("2414", answer.text)

    def test_the_step_limit_stops_the_run_without_inventing_an_answer(self):
        search_turn = {"tool_calls": [{"name": "search_documents", "args": {"query": "warranty"}}]}
        answer = self.run_agent([search_turn, search_turn, search_turn], max_steps=2)
        self.assertEqual(answer.stopped_reason, "step_limit")
        self.assertEqual(answer.text, "")
        self.assertEqual(len(answer.steps), 2)

    def test_an_exhausted_replay_is_a_model_error(self):
        model = ReplayModel([{"tool_calls": [{"name": "calculator", "args": {"expression": "1+1"}}]}])
        registry = build_registry(self.index)
        with self.assertRaises(ModelError):
            Agent(model, registry, max_steps=3).run("add one and one")


if __name__ == "__main__":
    unittest.main()
