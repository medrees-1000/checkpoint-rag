# Checkpoint RAG: Helix support assistant

A retrieval-augmented question-answering tool for Helix **support staff**. It
ingests Helix product docs (Markdown), internal runbooks (PDF) and past support
tickets (HTML) into Pinecone, retrieves the 5 chunks closest to a question and
has an OpenAI model answer using only those chunks, with the documents it
consulted. An eval harness scores 50 test questions for faithfulness, context
precision and answer relevancy. It is meant for internal use: some runbooks are
marked INTERNAL.

## Architecture

```mermaid
flowchart LR
    subgraph Ingest
        MD[Product docs .md] -->|split by heading| C[481 chunks]
        PDF[Runbooks .pdf] -->|split by section| C
        SCAN[5 scanned PDFs] -->|reviewed transcript| C
        HTML[Tickets .html] -->|one per ticket| C
        C -->|text-embedding-3-large| P[(Pinecone)]
    end
    subgraph Answer
        Q[Question] -->|same embedding model| P
        P -->|top 5 chunks| G[LLM with grounding prompt]
        G --> A[Answer + documents consulted]
    end
    subgraph Evals
        T[50 test questions] --> Q
        A --> J[DeepEval judge] --> R[JSON in evals/results/]
    end
```

Hybrid mode (off by default) adds in-memory BM25 keyword search and merges the
two rankings with Reciprocal Rank Fusion.

| File | What it does |
|---|---|
| `src/ingest.py` | Load, chunk, embed and store |
| `src/transcribe.py` | One-off transcription of scanned PDFs |
| `src/retrieve.py` | Semantic, keyword and hybrid search |
| `src/generate.py` | Prompt and answer |
| `src/pipeline.py` | Retrieve, then generate |
| `evals/harness.py` | Scores the test set |

## Chunking strategy

Chunks follow each document's own structure. There is **no fixed size and no
overlap**. The 481 chunks have a median of 231 characters and a maximum of 2,745.

| Type | How it is split | Why |
|---|---|---|
| Markdown (308 chunks) | By heading, levels 1 to 3. The intro under the title is merged into the first section | Each chunk covers one topic, and no near-empty intro competes in retrieval |
| PDF runbooks (158 chunks) | At ALL-CAPS section titles. `STEP n` lines are not split | A procedure stays together, so a warning is not separated from its step |
| HTML tickets (15 chunks) | One chunk per ticket, CSS and timestamps removed | Tickets are small, and details in the conversation stay with the resolution |

Every chunk includes its document title, so a small chunk can still be found.
Fixed-size chunks with overlap were rejected because they can cut a table or a
procedure in half. Whole documents were rejected because one vector would have to
cover several topics. I did not measure these alternatives.

**Scanned PDFs.** Five runbooks contain only page images. A vision model
transcribed them once, I checked the text against the pages and committed it
with each PDF's SHA-256. Ingest reads the committed text and stops if a PDF has
changed.

**Re-running ingest** overwrites chunks by a stable ID (`path#position`) and then
deletes IDs that were not produced. Use a dedicated Pinecone index.

## Retrieval strategy

**Improvement implemented: hybrid search** (BM25 plus semantic, merged with RRF).
I chose it because embeddings can miss exact tokens such as ticket numbers and
error codes, and RRF merges two rankings whose scores are on different scales.

**Measured before and after** on 15 questions of my own, generated with AI help
and kept separate from the test set. MRR is the mean reciprocal rank of the
first chunk from the expected document.

| Questions | Semantic (before): hit@5, MRR | Hybrid (after): hit@5, MRR |
|---|---|---|
| 10 general | 1.00, 0.95 | 0.90, 0.83 |
| 5 exact IDs and codes | 0.80, 0.70 | 1.00, 0.87 |
| All 15 | 0.93, 0.87 | 0.93, 0.84 |

**Result: hybrid is implemented but off by default.** It helped on IDs and codes
and hurt general questions, and the rule I fixed before the last run was to keep
it only if it matched semantic search on both numbers. To turn it on, set
`RETRIEVAL_MODE = "hybrid"` in `src/retrieve.py`. To repeat the measurement:
`uv run python -m evals.retrieval_check`.

The sample is small, so a different mix of questions could reverse the result. I
also tried a stop-word list for BM25: keyword MRR fell from 0.80 to 0.67, so I
removed it.

## Generation prompt

System message:

```
Answer the user's question using only facts supported by the provided context.
Answer what the context supports, explicitly state what the context does not
cover, and do not invent or assume facts beyond the context.
```

User message:

```
Context:
[<doc_id of chunk 1>]
<chunk 1 text>

[<doc_id of chunk 2>]
<chunk 2 text>
...

Question: <question>
```

Why this structure:

- **Rules in the system message, data in the user message**, so instructions and
  retrieved text stay apart.
- **Facts only from the context**, so the model does not invent policy.
- **State what is not covered**, so a user can tell "Helix does not offer this"
  from "the assistant did not find it". A strict "answer or refuse" prompt would
  throw away useful partial answers.
- **Each chunk labelled with its document**, so the model can tell sources apart.
  The list of documents consulted comes from chunk metadata, not from the model.

The instruction is not a guarantee: the model sometimes adds advice or leaves out
what is missing.

## Eval results

DeepEval, 50 test questions, semantic retrieval, k=5, generator and judge
`gpt-6-luna`.

| Metric | Score | Target |
|---|---|---|
| Faithfulness | **0.89** | at least 0.70 |
| Answer relevancy | **0.997** | none set |
| Context precision | **0.89** | at least 0.60 |

Faithfulness uses `penalize_ambiguous_claims=True`. By default DeepEval passes any
claim the context does not contradict: an invented "contact support" scored 1.0
by default and 0.5 with this setting.

An earlier run was re-scored with a second judge, `gpt-6-sol`, on the same answers
and chunks: faithfulness 0.89 became 0.94 and context precision 0.88 became 0.89.

### Failure cases

**1. Retrieval ranking (Q020): "What's the support response SLA on Pro?"**
Context precision 0.20. The answer (8 hours) was right, but the chunk stating it
ranked 5th of 5, behind SLA and VIP runbook sections that share the words
"response" and "SLA". At k=4 the answer would have been lost. A reranker is the
likely fix.

**2. Incomplete retrieval, partly judge error (Q039): "How is overage usage
billed on the Pro plan?"** Faithfulness 0.33. The plans page, which states Pro's
10,000-run limit, was not retrieved. The model took the number from one
customer's ticket and said the context did not give it generally. The judge also
marked "billed at the end of the month" as unsupported, although a retrieved
chunk says exactly that.

**3. Evaluation noise (Q033): "How do I rotate an API key safely?"**
Faithfulness 0.50. The judge said the steps to update the application, verify the
new key and delete the old one were invented. All three are in the retrieved
authentication chunk. The answer was right and the score was wrong.

Scores also move between runs: one question scored 0.50 in one full run and 1.00
in the next.

## How to run

Needs [uv](https://docs.astral.sh/uv/), Python 3.12 or later, and OpenAI and
Pinecone API keys.

```bash
git clone https://github.com/medrees-1000/checkpoint-rag.git && cd checkpoint-rag && uv sync
cp .env.example .env    # then fill in OPENAI_API_KEY, PINECONE_API_KEY, PINECONE_INDEX_NAME
uv run python -m src.ingest --corpus ./corpus
uv run python -m src.pipeline "What should I check before rolling back a deploy?"
uv run python -m evals.harness    # paid model calls; add --limit 3 for a trial
```

Tests need no keys: `uv run python -m pytest tests/`.

## With another week

1. **A larger question set of my own, plus context recall.** Every change below
   needs it, and today a missing chunk does not show in either target.
2. **A reranker** over the top 20 (Q020). Measure context precision and added time
   per question.
3. **Pull in neighbouring sections** of each retrieved chunk (Q039, and the 10 of
   50 questions that did not retrieve every expected document).
4. **Send questions containing a ticket number or error code to hybrid search**
   and the rest to semantic.
5. **Check the judge against about 20 hand-labelled answers** (Q033 shows it can
   be wrong).

Design decisions and their alternatives are recorded in [DECISIONS.md](DECISIONS.md).
