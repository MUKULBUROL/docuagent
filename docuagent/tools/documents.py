"""The retrieval tool the model calls before answering about the documents."""

from ..errors import CorpusError, ToolError
from .base import Tool

MAX_TOP_K = 10


class SearchDocumentsTool(Tool):
    """Searches the local document folder and returns the best passages."""

    name = "search_documents"
    description = (
        "Search the local document folder and return the passages that best match a query. "
        "Call this before answering any question about the documents, and cite the chunk ids "
        "it returns."
    )
    parameters = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "What to look for, as a few keywords or a short question.",
            },
            "top_k": {
                "type": "integer",
                "description": f"How many passages to return, 1 to {MAX_TOP_K}. Default 3.",
            },
        },
        "required": ["query"],
    }

    def __init__(self, index, default_top_k=3):
        self.index = index
        self.default_top_k = default_top_k

    def run(self, query, top_k=None):
        if not isinstance(query, str) or not query.strip():
            raise ToolError("search_documents: query must be a non-empty string")
        if top_k is None:
            top_k = self.default_top_k
        if isinstance(top_k, bool) or not isinstance(top_k, int):
            raise ToolError("search_documents: top_k must be a whole number")
        if top_k < 1 or top_k > MAX_TOP_K:
            raise ToolError(f"search_documents: top_k must be between 1 and {MAX_TOP_K}")
        try:
            hits = self.index.search(query, top_k=top_k)
        except CorpusError as exc:
            raise ToolError(f"search_documents: {exc}") from exc
        return {
            "query": query,
            "results": [
                {
                    "chunk_id": hit.chunk_id,
                    "doc_id": hit.doc_id,
                    "title": hit.title,
                    "score": hit.score,
                    "text": hit.text,
                }
                for hit in hits
            ],
        }
