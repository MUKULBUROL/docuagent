"""Command line: ask a question, run the evaluation, look at retrieval."""

import argparse
import os
import sys

from .agent import DEFAULT_MAX_STEPS, Agent, render_trace
from .errors import DocuAgentError
from .evaluation import SCENARIOS, run_all, summarise
from .gemini import DEFAULT_MODEL, GeminiModel, ReplayModel
from .search import SearchIndex

DEFAULT_CORPUS = os.environ.get("DOCUAGENT_CORPUS") or os.path.join("data", "corpus")


def build_parser():
    parser = argparse.ArgumentParser(
        prog="docuagent",
        description="A small tool-using agent over a folder of documents.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    ask = sub.add_parser("ask", help="ask one question")
    ask.add_argument("question", help="the question to answer")
    ask.add_argument("--corpus", default=DEFAULT_CORPUS, help="document folder")
    ask.add_argument(
        "--replay",
        metavar="FILE",
        help="replay scripted model turns instead of calling Gemini (no key needed)",
    )
    ask.add_argument("--show-trace", action="store_true", help="print every step")
    ask.add_argument("--max-steps", type=int, default=DEFAULT_MAX_STEPS)
    ask.add_argument("--model", default=os.environ.get("DOCUAGENT_MODEL") or DEFAULT_MODEL)
    ask.add_argument("--api-key", default=None, help="Gemini key; defaults to GEMINI_API_KEY")
    ask.add_argument("--top-k", type=int, default=3, help="passages per search")

    evaluate = sub.add_parser("eval", help="run the six scenarios, offline")
    evaluate.add_argument("--corpus", default=DEFAULT_CORPUS, help="document folder")

    search = sub.add_parser("search", help="show what retrieval returns for a query")
    search.add_argument("query")
    search.add_argument("--corpus", default=DEFAULT_CORPUS, help="document folder")
    search.add_argument("--top-k", type=int, default=3)
    return parser


def _ask(args):
    index = SearchIndex.from_folder(args.corpus)
    registry = _registry(index, args.top_k)
    if args.replay:
        model = ReplayModel.from_file(args.replay)
    else:
        model = GeminiModel(api_key=args.api_key, model=args.model)
    answer = Agent(model, registry, max_steps=args.max_steps).run(args.question)

    if args.show_trace:
        print(render_trace(answer))
        print()
    if answer.stopped_reason == "step_limit":
        print(
            f"Stopped at the {args.max_steps} step limit without an answer. "
            "Raise --max-steps or narrow the question."
        )
        return 1
    print(answer.text)
    if answer.citations:
        print()
        print("Documents retrieved: " + ", ".join(answer.citations))
    return 0


def _registry(index, top_k):
    from .tools import build_registry

    return build_registry(index, default_top_k=top_k)


def _eval(args):
    index = SearchIndex.from_folder(args.corpus)
    results = run_all(index)
    for result in results:
        mark = "pass" if result.passed else "FAIL"
        print(f"{mark}  {result.name}")
        for failure in result.failures:
            print(f"      {failure}")
    passed, total = summarise(results)
    print()
    print(f"{passed}/{total} scenarios pass")
    return 0 if passed == total else 1


def _search(args):
    index = SearchIndex.from_folder(args.corpus)
    for hit in index.search(args.query, top_k=args.top_k):
        preview = hit.text[:120].replace("\n", " ")
        print(f"{hit.score:>6}  {hit.chunk_id:<28} {preview}")
    return 0


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    handlers = {"ask": _ask, "eval": _eval, "search": _search}
    try:
        return handlers[args.command](args)
    except DocuAgentError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except FileNotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
