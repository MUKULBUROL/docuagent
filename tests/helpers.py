"""Shared paths for the tests."""

import os

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORPUS = os.path.join(REPO_ROOT, "data", "corpus")
EXAMPLES = os.path.join(REPO_ROOT, "examples")
