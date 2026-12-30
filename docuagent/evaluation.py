"""Six fixed scenarios that check the loop end to end, offline.

Each scenario scripts the model's turns and then checks the run: which tools it
called, what the answer says, which documents it cited, and why it stopped. The
tools themselves run for real against data/corpus, so a passing scenario is a
passing trace of the real tools, not a mock.
"""

from dataclasses import dataclass, field

from .agent import Agent
from .gemini import ReplayModel
from .tools import build_registry


@dataclass
class Scenario:
    """One question, the model turns it takes, and what has to be true."""

    name: str
    question: str
    turns: list
    expected_tools: list
    expected_substrings: list = field(default_factory=list)
    expected_stopped_reason: str = "final_answer"
    expected_citations: list = field(default_factory=list)
    max_steps: int = 6


@dataclass
class ScenarioResult:
    name: str
    passed: bool
    failures: list = field(default_factory=list)


def _search(query, top_k=3):
    return {"name": "search_documents", "args": {"query": query, "top_k": top_k}}


SCENARIOS = [
    Scenario(
        name="search_only",
        question="How often should the Halo 3 rain gauge be cleaned?",
        turns=[
            {"tool_calls": [_search("halo 3 rain gauge cleaning interval")]},
            {
                "text": (
                    "Every 30 days. The manual lists the rain gauge funnel and bucket under "
                    "maintenance, and names debris in the funnel as the usual cause of "
                    "under-reported rainfall (halo-3-manual#2)."
                )
            },
        ],
        expected_tools=["search_documents"],
        expected_substrings=["every 30 days"],
        expected_citations=["halo-3-manual"],
    ),
    Scenario(
        name="calculator",
        question="A Halo 3 is listed at 240. What is 18 percent of that?",
        turns=[
            {"tool_calls": [{"name": "calculator", "args": {"expression": "0.18 * 240"}}]},
            {"text": "18 percent of 240 is 43.2."},
        ],
        expected_tools=["calculator"],
        expected_substrings=["43.2"],
    ),
    Scenario(
        name="unit_conversion",
        question="The Halo 3 battery lasts about 180 days. How many hours is that?",
        turns=[
            {
                "tool_calls": [
                    {
                        "name": "convert_units",
                        "args": {"value": 180, "from_unit": "day", "to_unit": "hour"},
                    }
                ]
            },
            {"text": "180 days is 4320 hours."},
        ],
        expected_tools=["convert_units"],
        expected_substrings=["4320"],
    ),
    Scenario(
        name="search_then_convert",
        question="Roughly how many hours does the Ember probe's battery last?",
        turns=[
            {"tool_calls": [_search("ember probe battery life days")]},
            {
                "tool_calls": [
                    {
                        "name": "convert_units",
                        "args": {"value": 180, "from_unit": "day", "to_unit": "hour"},
                    }
                ]
            },
            {
                "text": (
                    "About 4320 hours. The Ember manual gives 180 days at the default 15 minute "
                    "sampling interval, and a shorter interval drains the cell faster "
                    "(ember-probe-manual#0)."
                )
            },
        ],
        expected_tools=["search_documents", "convert_units"],
        expected_substrings=["4320"],
        expected_citations=["ember-probe-manual"],
    ),
    Scenario(
        name="tool_error_recovery",
        question="How many metres are there in 12 furlongs?",
        turns=[
            {
                "tool_calls": [
                    {
                        "name": "convert_units",
                        "args": {"value": 12, "from_unit": "furlong", "to_unit": "m"},
                    }
                ]
            },
            {
                "tool_calls": [
                    {"name": "calculator", "args": {"expression": "12 * 201.168"}}
                ]
            },
            {
                "text": (
                    "About 2414.02 metres. The unit table has no furlong, so the converter "
                    "refused; I used the definition of a furlong, 201.168 metres, and did the "
                    "arithmetic with the calculator."
                )
            },
        ],
        expected_tools=["convert_units", "calculator"],
        expected_substrings=["2414"],
    ),
    Scenario(
        name="unanswerable_question",
        question="What does the Halo 3 cost?",
        turns=[
            {"tool_calls": [_search("halo 3 price and cost")]},
            {
                "text": (
                    "The documents do not give a price for the Halo 3. The warranty and "
                    "shipping documents mention repairs, refunds and return shipping, but no "
                    "sale price, so I cannot answer that from this corpus."
                )
            },
        ],
        expected_tools=["search_documents"],
        expected_substrings=["do not give a price"],
        expected_citations=["halo-3-manual"],
    ),
]


def run_scenario(scenario, index):
    """Run one scenario and report what failed, if anything."""
    registry = build_registry(index)
    model = ReplayModel(scenario.turns, model=f"replay:{scenario.name}")
    answer = Agent(model, registry, max_steps=scenario.max_steps).run(scenario.question)

    failures = []
    if answer.tool_calls != scenario.expected_tools:
        failures.append(
            f"tools called {answer.tool_calls}, expected {scenario.expected_tools}"
        )
    if answer.stopped_reason != scenario.expected_stopped_reason:
        failures.append(
            f"stopped with {answer.stopped_reason}, expected {scenario.expected_stopped_reason}"
        )
    lowered = answer.text.lower()
    for needle in scenario.expected_substrings:
        if needle.lower() not in lowered:
            failures.append(f"answer does not contain {needle!r}")
    for doc_id in scenario.expected_citations:
        if doc_id not in answer.citations:
            failures.append(f"answer does not cite {doc_id}")
    return ScenarioResult(name=scenario.name, passed=not failures, failures=failures)


def run_all(index, scenarios=None):
    """Run every scenario against one index."""
    return [run_scenario(scenario, index) for scenario in (scenarios or SCENARIOS)]


def summarise(results):
    """(passed, total) for a list of results."""
    return sum(1 for result in results if result.passed), len(results)
