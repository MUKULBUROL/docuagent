"""Chunking and retrieval over the sample corpus."""

import unittest

from docuagent.corpus import build_chunks, chunk_text, load_documents
from docuagent.errors import CorpusError, ToolError
from docuagent.search import SearchIndex
from docuagent.tools import SearchDocumentsTool
from tests.helpers import CORPUS


class ChunkingTests(unittest.TestCase):
    def test_chunk_ids_are_sequential_and_unique(self):
        chunks = build_chunks(load_documents(CORPUS))
        self.assertTrue(chunks)
        ids = [chunk.chunk_id for chunk in chunks]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(chunks[0].chunk_id, f"{chunks[0].doc_id}#0")
        per_document = {}
        for chunk in chunks:
            per_document.setdefault(chunk.doc_id, []).append(chunk.index)
        for doc_id, indexes in per_document.items():
            self.assertEqual(indexes, list(range(len(indexes))), doc_id)

    def test_chunks_stay_within_the_size_limit(self):
        chunks = build_chunks(load_documents(CORPUS), max_chars=500, overlap=50)
        self.assertTrue(all(len(chunk.text) <= 500 for chunk in chunks))

    def test_chunking_loses_no_words(self):
        text = "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu"
        chunks = chunk_text(text, max_chars=40, overlap=10)
        self.assertGreater(len(chunks), 1)
        covered = set(" ".join(chunks).split())
        self.assertEqual(covered, set(text.split()))


class RetrievalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = SearchIndex.from_folder(CORPUS)

    def test_the_right_passage_ranks_first(self):
        hits = self.index.search("how often should the halo 3 rain gauge be cleaned", top_k=3)
        self.assertEqual(hits[0].chunk_id, "halo-3-manual#2")
        self.assertIn("every 30 days", hits[0].text)

    def test_top_k_is_respected_and_scores_descend(self):
        hits = self.index.search("battery life", top_k=2)
        self.assertEqual(len(hits), 2)
        self.assertGreaterEqual(hits[0].score, hits[1].score)

    def test_the_tool_refuses_an_empty_query(self):
        tool = SearchDocumentsTool(self.index)
        for query in ("", "   ", None):
            with self.subTest(query=query):
                with self.assertRaises(ToolError):
                    tool.run(query)
        with self.assertRaises(ToolError):
            tool.run("warranty", top_k=0)
        with self.assertRaises(CorpusError):
            SearchIndex.from_folder("/nonexistent/corpus/folder")


if __name__ == "__main__":
    unittest.main()
