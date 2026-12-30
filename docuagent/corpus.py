"""Loading the document folder and cutting it into chunks."""

import os
from dataclasses import dataclass

from .errors import CorpusError

SUPPORTED_SUFFIXES = (".md", ".txt")


@dataclass(frozen=True)
class Document:
    """One file in the corpus."""

    doc_id: str
    title: str
    text: str


@dataclass(frozen=True)
class Chunk:
    """A passage the agent can cite, such as halo-3-manual#2."""

    doc_id: str
    title: str
    index: int
    text: str

    @property
    def chunk_id(self):
        return f"{self.doc_id}#{self.index}"


def _title_of(text, fallback):
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            return stripped[2:].strip()
        if stripped:
            break
    return fallback


def load_documents(root):
    """Read every .md and .txt file in a folder, sorted by file name."""
    if not os.path.isdir(root):
        raise CorpusError(f"document folder not found: {root}")
    documents = []
    for name in sorted(os.listdir(root)):
        if name.startswith(".") or not name.lower().endswith(SUPPORTED_SUFFIXES):
            continue
        path = os.path.join(root, name)
        if not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        if not text.strip():
            continue
        stem = os.path.splitext(name)[0]
        documents.append(Document(doc_id=stem, title=_title_of(text, stem), text=text))
    if not documents:
        raise CorpusError(f"no .md or .txt documents in {root}")
    return documents


def chunk_text(text, max_chars=700, overlap=100):
    """Cut text into word-aligned windows of at most max_chars characters.

    Consecutive chunks share about `overlap` characters, so a sentence that
    straddles a boundary is still readable in one of them. Chunking is
    deliberately this dumb: no sentence parsing, no headings, one rule.
    """
    if max_chars < 40:
        raise ValueError("max_chars must be at least 40")
    if overlap < 0 or overlap >= max_chars:
        raise ValueError("overlap must be at least 0 and smaller than max_chars")
    words = text.split()
    if not words:
        return []
    chunks = []
    current = []
    current_len = 0
    for word in words:
        added = len(word) + (1 if current else 0)
        if current and current_len + added > max_chars:
            chunks.append(" ".join(current))
            tail = []
            tail_len = 0
            for kept in reversed(current):
                if tail_len + len(kept) + 1 > overlap:
                    break
                tail.insert(0, kept)
                tail_len += len(kept) + 1
            current = tail
            current_len = tail_len
            added = len(word) + (1 if current else 0)
        current.append(word)
        current_len += added
    if current:
        chunks.append(" ".join(current))
    return [chunk for chunk in chunks if chunk.strip()]


def build_chunks(documents, max_chars=700, overlap=100):
    """Chunk every document, keeping document order and chunk order."""
    chunks = []
    for document in documents:
        for index, piece in enumerate(chunk_text(document.text, max_chars, overlap)):
            chunks.append(
                Chunk(doc_id=document.doc_id, title=document.title, index=index, text=piece)
            )
    return chunks
