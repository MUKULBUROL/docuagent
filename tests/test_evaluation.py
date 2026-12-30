"""The six scenarios, run for real against the sample corpus."""

import unittest

from docuagent.evaluation import SCENARIOS, run_all, summarise
from docuagent.search import SearchIndex
from tests.helpers import CORPUS


class EvaluationTests(unittest.TestCase):
    def test_all_six_scenarios_pass(self):
        index = SearchIndex.from_folder(CORPUS)
        results = run_all(index)
        failures = {result.name: result.failures for result in results if not result.passed}
        passed, total = summarise(results)
        self.assertEqual(total, 6)
        self.assertEqual(passed, 6, f"failing scenarios: {failures}")
        self.assertEqual(len({scenario.name for scenario in SCENARIOS}), 6)


if __name__ == "__main__":
    unittest.main()
