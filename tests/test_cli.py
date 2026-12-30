"""The command line, end to end, with no API key."""

import io
import os
import unittest
from contextlib import redirect_stdout

from docuagent.cli import main
from tests.helpers import CORPUS, EXAMPLES


class CliTests(unittest.TestCase):
    def test_ask_with_a_replay_file_needs_no_key(self):
        buffer = io.StringIO()
        code = None
        with redirect_stdout(buffer):
            code = main(
                [
                    "ask",
                    "How many hours does the Ember probe's battery last?",
                    "--corpus",
                    CORPUS,
                    "--replay",
                    os.path.join(EXAMPLES, "replay_example.json"),
                    "--show-trace",
                ]
            )
        output = buffer.getvalue()
        self.assertEqual(code, 0)
        self.assertIn("4320", output)
        self.assertIn("convert_units", output)
        self.assertIn("documents retrieved", output.lower())


if __name__ == "__main__":
    unittest.main()
