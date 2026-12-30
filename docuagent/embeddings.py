"""Two ways to turn text into vectors.

HashingEmbedder is deterministic and needs nothing: no key, no model download,
no network. GeminiEmbedder calls the real embeddings endpoint when a key is set.
"""

import hashlib
import math
import re

TOKEN_RE = re.compile(r"[a-z0-9]+")


def cosine(left, right):
    """Cosine similarity between two vectors, 0.0 when either is empty."""
    if len(left) != len(right):
        raise ValueError("vectors must be the same length")
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(a * a for a in left))
    right_norm = math.sqrt(sum(b * b for b in right))
    if left_norm == 0.0 or right_norm == 0.0:
        return 0.0
    return dot / (left_norm * right_norm)


class HashingEmbedder:
    """Bag-of-words vectors from a stable hash.

    Each word increments one bucket, chosen with blake2b rather than the built-in
    hash(), because Python salts hash() per process and the index has to be the
    same on every run. This is weaker than a real embedding model: it knows
    nothing about meaning, only about which words appear. It exists so the whole
    loop can run offline, and the search score mixes it with keyword overlap to
    make up for some of that weakness.
    """

    name = "hashing"

    def __init__(self, dimensions=512):
        if dimensions < 8:
            raise ValueError("dimensions must be at least 8")
        self.dimensions = dimensions

    def embed(self, texts):
        return [self._embed_one(text) for text in texts]

    def _embed_one(self, text):
        vector = [0.0] * self.dimensions
        for token in TOKEN_RE.findall(text.lower()):
            digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
            vector[int.from_bytes(digest, "big") % self.dimensions] += 1.0
        norm = math.sqrt(sum(value * value for value in vector))
        if norm:
            vector = [value / norm for value in vector]
        return vector
