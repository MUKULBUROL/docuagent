# DocuAgent

A small tool-using agent in Python. It takes a question, decides which of three
tools to call (document search over a local folder, a safe calculator, a unit
converter), reads the results and answers with the document passages it used.

Built around Gemini function calling. No SDK, no third-party packages: the live
client posts to the Gemini REST endpoint with `urllib`.

## What is verified, and what is not

I would rather you know exactly where this stands than have to find out in an
interview.

| Claim | Status |
| --- | --- |
| 38 unit tests pass | Verified, `python -m unittest discover -s tests -t .`, Python 3.10.12 |
| 6/6 evaluation scenarios pass | Verified, `python -m docuagent eval` |
| The full loop runs with no API key and no network | Verified, replay mode |
| Live Gemini calls | **Not verified.** No key was used while building this. Your first real run is the one that proves it. |
| Docker image | **Not verified.** The Dockerfile is untested; nothing was built. |
| Sample documents | Fictional. Thornbury Instruments is a made-up company. |

## Quickstart, no API key needed

```bash
git clone https://github.com/MUKULBUROL/docuagent.git
cd docuagent

# 6 scenarios, offline: each one scripts the model's turns and runs the real tools
python -m docuagent eval

# the whole loop on one question, with every step printed
python -m docuagent ask "How many hours does the Ember probe's battery last?" \
  --replay examples/replay_example.json --show-trace

# what retrieval returns for a query, with scores
python -m docuagent search "how often should the rain gauge be cleaned"
```

Python 3.10 or newer. Nothing to install.

Replay mode scripts the model's turns only. The tools it asks for really run
against `data/corpus`, so a replayed trace is a real trace of the tools. It is
also how the tests run without a key and without a network call.

## Running it live

```bash
cp .env.example .env          # then put your key in it
export GEMINI_API_KEY=...     # the CLI reads the environment, it does not load .env itself
python -m docuagent ask "What is the warranty period?" --show-trace
```

`--model` overrides the model name. `--max-steps` sets the step limit, 6 by
default.

## The three tools

| Tool | What it does | What it refuses |
| --- | --- | --- |
| `search_documents(query, top_k)` | Hybrid search over the chunks of `data/corpus`, returns passages with chunk ids like `halo-3-manual#2` | An empty query, `top_k` outside 1 to 10 |
| `calculator(expression)` | One arithmetic expression, parsed with `ast` and walked against a node whitelist | Any name, call, attribute or import, exponents above 64, division by zero |
| `convert_units(value, from_unit, to_unit)` | Length, mass, data size, time, temperature, from an explicit factor table | Unknown units, and units from different families |

Tool errors go back to the model as data, not as a crash: it can fix its
arguments or tell the reader what it could not do. A tool that raises an
unexpected exception is caught and reported the same way, so one broken tool
cannot end the run.

## How the loop works

1. The question goes in with the system instruction and the three tool specs.
2. The model either answers, or asks for one or more tool calls.
3. Each call runs. Results go back as `functionResponse` parts.
4. Repeat, up to the step limit.

At the step limit the run stops and says so: `stopped_reason` is `step_limit`
and the answer text is empty. It does not invent an answer to look finished.

## Design decisions worth knowing

- **A step limit, not a timeout.** A loop that cannot stop is a loop that bills
  you. Six steps covers search, then a calculation or conversion, then an answer.
- **Errors go back to the model.** A converter that refuses `furlong` teaches the
  model to use a unit that exists. A crash would have ended the run.
- **The calculator is not `eval`.** It parses with `ast` and walks a whitelist.
  `os.system('ls')` is a syntax error to this tool, by design.
- **Chunking is deliberately dumb.** Word-aligned windows of about 700
  characters with 100 characters of overlap. No sentence parsing, no headings.
  It is one rule you can hold in your head, and the chunks line up with the
  citations.
- **Retrieval is hybrid.** 80 percent rare-word-weighted keyword overlap, 20
  percent cosine over embeddings. With a real embedding model the cosine carries
  meaning. With the offline hashing embedder it does not, and the keyword half
  keeps retrieval honest. The hashing embedder exists so nothing has to be
  downloaded to run the tests.
- **The transcript is its own type.** `Answer`, `Step`, `ToolCall`, `ToolResult`.
  Printing a trace, testing a loop and recording a replay all read the same
  objects.

## Project layout

```
docuagent/
  docuagent/
    agent.py          the loop and the trace renderer
    cli.py            ask, eval, search
    corpus.py         loading and chunking the documents
    embeddings.py     the offline hashing embedder
    search.py         the index and the hybrid score
    gemini.py         the live client, and the replay model
    evaluation.py     six scenarios
    transcript.py     the data types
    tools/            calculator, unit converter, document search
  data/corpus/        six fictional documents
  examples/           a replay script
  tests/              38 tests
```

## Tests

```bash
python -m unittest discover -s tests -t .     # 38 tests
python -m docuagent eval                       # 6/6 scenarios
```

The tests cover the calculator's refusals, every unit family and both
temperature directions, chunking, retrieval ranking, the loop (tool calls,
errors fed back, citations, the step limit, an exhausted replay) and one end to
end run of the CLI.

## Limits

- Retrieval is lexical at heart. Ask it something the documents phrase
  differently and it will miss. A real embedding model plus a reranker is the
  fix, and neither is here.
- The corpus is six short documents. No PDF parsing, no OCR, no index on disk;
  everything is rebuilt at start up, which is fine at this size and wrong at
  ten thousand files.
- No conversation memory. One question, one run.
- The live path has never been exercised. If it fails, the most likely cause is
  the request or response shape in `gemini.py`, and `parse_response` is where to
  look first.
