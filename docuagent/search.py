"""Retrieval over the chunked corpus."""

import math
import re
from dataclasses import dataclass

from .corpus import build_chunks, load_documents
from .embeddings import HashingEmbedder, cosine
from .errors import CorpusError

TOKEN_RE = re.compile(r"[a-z0-9]+")

STOPWORDS = frozenset(
    """a an and are as at be been by do does did for from has have how i if in into
    is it its of on or our that the their then there these they this to was were what
    when where which who why will with you your""".split()
)


def stem(token):
    """A deliberately crude stemmer: enough to match "cleaned" with "clean".

    It strips one common suffix, nothing more. A real stemmer or a real
    embedding model would do better; this keeps the project dependency-free and
    is honest about being a shortcut.
    """
    for suffix in ("ing", "ed", "es", "s"):
        if token.endswith(suffix) and len(token) - len(suffix) >= 3:
            return token[: -len(suffix)]
    return token


def tokens_of(text):
    """Lowercase word tokens, stopwords and single characters dropped, then stemmed."""
    return [
        stem(token)
        for token in TOKEN_RE.findall(text.lower())
        if token not in STOPWORDS and len(token) > 1
    ]


@dataclass(frozen=True)
class SearchHit:
    """One retrieved passage and why it scored the way it did."""

    chunk_id: str
    doc_id: str
    title: str
    score: float
    text: str


class SearchIndex:
    """Holds the chunks and their vectors; answers a query with the best few.

    The score is a hybrid: 80 percent keyword overlap, 20 percent cosine over
    the embeddings. With a real embedding model the cosine carries meaning; with
    the offline hashing embedder it does not, and the keyword half keeps
    retrieval honest. Inside the keyword half each query word is weighted by
    how rare it is in the corpus, so "gauge" counts for more than "the station".
    """

    def __init__(self, chunks, embedder=None, lexical_weight=0.8):
        self.chunks = list(chunks)
        if not self.chunks:
            raise CorpusError("cannot index an empty document set")
        if not 0.0 <= lexical_weight <= 1.0:
            raise ValueError("lexical_weight must be between 0 and 1")
        self.embedder = embedder or HashingEmbedder()
        self.lexical_weight = lexical_weight
        self._vectors = self.embedder.embed([chunk.text for chunk in self.chunks])
        self._token_sets = [set(tokens_of(chunk.text)) for chunk in self.chunks]
        self._idf = self._build_idf()

    def _build_idf(self):
        total = len(self.chunks)
        counts = {}
        for token_set in self._token_sets:
            for token in token_set:
                counts[token] = counts.get(token, 0) + 1
        return {token: math.log(1.0 + total / (1.0 + seen)) for token, seen in counts.items()}

    def _weight(self, token):
        return self._idf.get(token, 1.0)

    @classmethod
    def from_folder(cls, folder, max_chars=700, overlap=100, embedder=None):
        documents = load_documents(folder)
        return cls(build_chunks(documents, max_chars, overlap), embedder=embedder)

    def search(self, query, top_k=3):
        query_tokens = tokens_of(query)
        if not query_tokens:
            raise CorpusError("the query has no searchable words")
        query_set = set(query_tokens)
        query_weight = sum(self._weight(token) for token in query_set)
        query_vector = self.embedder.embed([query])[0]
        scored = []
        for chunk, vector, chunk_tokens in zip(self.chunks, self._vectors, self._token_sets):
            matched = query_set & chunk_tokens
            lexical = sum(self._weight(token) for token in matched) / query_weight
            semantic = cosine(query_vector, vector)
            score = self.lexical_weight * lexical + (1.0 - self.lexical_weight) * semantic
            scored.append((score, chunk))
        scored.sort(key=lambda pair: (-pair[0], pair[1].chunk_id))
        return [
            SearchHit(
                chunk_id=chunk.chunk_id,
                doc_id=chunk.doc_id,
                title=chunk.title,
                score=round(score, 4),
                text=chunk.text,
            )
            for score, chunk in scored[:top_k]
        ]
