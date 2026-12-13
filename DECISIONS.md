# Decisions

## 1. Image-only PDFs (5 of the 25 runbooks)

`pypdf` extracts no text from `onboarding-checklist`, `qbr-template`,
`custom-sla-handling`, `plan-downgrade-workflow` and `vip-escalation`.

**Choice:** a vision LLM transcribes each page once. I check the text against the
page image and commit it, with the SHA-256 of the source PDF. Ingest reads the
committed text and never calls the vision model. If a PDF's hash no longer
matches, ingest stops with a clear message.

**Alternatives:**
- Local OCR (Tesseract): free and repeatable, but everyone who runs ingest needs
  a system install.
- Skip and log: simplest, but those documents could never be retrieved.

**Why:** 5 pages is small enough to review in full, the cost should be tiny
(estimate, not checked), and graders need nothing extra to install. Committed
text means what gets ingested is what was reviewed.

**Rejection rule:** any wrong, missing or added number, name or step fails the
page. Formatting differences are fine.

## 2. Chunking

**Choice:** split by structure (headings, ticket parts, runbook sections) and put
the document title in each chunk's text. The doc ID (path relative to `corpus/`)
goes in metadata.

**Alternatives:**
- Whole document: nothing loses context, but one vector has to cover several topics.
- Fixed size with overlap: one rule for every file type, but it can cut a table or
  a procedure in half.

**Why:** each chunk is about one thing, and the title keeps a small chunk findable.

**Not yet proven:** compare against whole-document chunks using 10 questions I
write myself (never `evals/test_set.json`), same k, measuring hit rate@k, MRR and
precision@k.

**Tickets:** one chunk per ticket, with the ID and title in the text and the CSS
removed. Alternatives: conversation and resolution as two chunks, or one per
message (questions get split from answers, and sign-offs become noise). Why: the
whole ticket is small, and details such as the 50 ms delay in HX-1156 appear only
in the conversation, so they stay with the outcome.

**Runbooks:** split at ALL-CAPS section headings. `STEP n` lines are not split, so
a procedure stays in one chunk. Alternative: one chunk per step. Why: retrieving
only some steps could drop a warning, such as the database check in step 2 of
`deploy-rollback`.

## 3. Tiny intro chunks

**Choice:** merge each product doc's intro (the text under the title) into its
first section.

**Alternatives:** keep it as its own chunk (can take a top-k place without
answering anything) or drop it (loses information).

**Why:** no text is lost and no near-empty chunk competes in retrieval. The effect
on hit rate, MRR and precision@k is expected, not yet measured.

## 4. HTML parsing for tickets

**Choice:** BeautifulSoup. **Alternative:** the built-in `html.parser`, with no new
dependency. **Why:** less code to maintain and explain.

## 5. What the vision model receives

**Choice:** the page image, pulled out with `pypdf`. **Alternative:** send the PDF
file and let OpenAI render it, which is less code. **Why:** I control and can see
exactly what the model receives. Better accuracy is not measured. Limit: it
assumes one image per page, and the code checks this.

## 6. Embedding model

**Choice:** `text-embedding-3-large` (3072 dimensions), for chunks and questions.
**Alternative:** `text-embedding-3-small` (1536 dimensions, cheaper). **Why:** the
cost difference is negligible at this size and it benchmarks slightly higher. The
gain on this corpus is not measured.

## 7. Vector IDs and re-runs

**Choice:** IDs built from doc ID and chunk position. Upload first, then delete
any ID that was not produced this run.

**Alternatives:** random IDs (duplicates on every run), or empty the index and
refill it (search is broken while it runs, and stays empty if the run fails).

**Why:** re-running ingest leaves exactly the current chunks. Verified: two runs
both gave 481 records.

## 8. Retrieval: hybrid search, merged by rank

**Choice:** semantic search plus keyword search, merged with Reciprocal Rank
Fusion (RRF), equal weights to start.

**Alternatives:**
- Similarity only: simplest, but can miss exact tokens such as `429` or `HX-1156`.
- MMR: less repetition, but does nothing for exact tokens.
- Min-max merge: keeps score gaps, but can turn a tiny gap into a huge one.
- Z-score merge: less distorted by one extreme score, harder to explain.
- Reranker: possibly the best ordering, but another model call per question.

**Why:** the two searches cover each other's blind spots, and their scores are on
different scales, which ranks avoid. Accepted cost: RRF loses the size of a gap,
so a weak chunk can look nearly as good as a strong one.

**Not yet proven:** that hybrid beats similarity only, and that equal weights are
right. Add a reranker only if the right chunk is retrieved but ranked too low.

**How to measure:** my own questions, each with a known source document. Run
similarity and hybrid with the same question text, chunks and k; compare hit
rate@k and MRR.

**Measured (10 questions written by Claude, k=5):** semantic hit@5 1.00, MRR 0.95;
keyword 0.80, 0.80; hybrid 0.90, 0.83. On these questions hybrid is **worse** than
semantic alone: one right document dropped out of the top 5 and another fell from
1st to 3rd.

**Rule, fixed before the next run:** add 5 exact-ID and code questions
(`evals/my_code_questions.txt`, by Claude). On all 15, keep hybrid only if it
matches or beats semantic on both hit rate@5 and MRR; otherwise use semantic.

**Result (15 questions, k=5), and final choice: semantic only.**

| Method | 10 general: hit, MRR | 5 code: hit, MRR | All 15: hit, MRR |
|---|---|---|---|
| Semantic | 1.00, 0.95 | 0.80, 0.70 | 0.93, 0.87 |
| Hybrid | 0.90, 0.83 | 1.00, 0.87 | 0.93, 0.84 |

Hybrid is better on exact IDs and codes and worse on general questions. To switch,
set `RETRIEVAL_MODE = "hybrid"` in `src/retrieve.py`. Revisit if real questions
are mostly IDs and codes.

## 9. Where keyword search runs

**Choice:** BM25 in memory, over the chunks from `load_corpus`.
**Alternative:** a second, sparse Pinecone index. **Why:** we have 481 chunks, so
there is no scale problem, and it is easier to see and explain. **Revisit if** the
corpus grows enough that rebuilding at each start is too slow.

## 10. How keyword search splits text into words

**Choice:** lowercase, keep runs of letters and numbers, so `HX-1156` becomes
`hx` and `1156`.

**Alternatives:** split on spaces (case and punctuation block matches), keep
hyphens (`1156` alone would not find `HX-1156`), add stemming (another package,
can merge unrelated words such as `general` and `generate`).

**Why:** people may not type the whole ID. Accepted cost: looser matching, and
`429` does not match `429s`.

## 11. Stop words in keyword search

**First choice (later removed, see the end):** a short stop list of our own,
applied in `tokenize`, so to both chunks and questions.

**Alternatives:** a library list (another package, may drop words such as `not`
or `under`), or leave it to RRF.

**Why:** every word is visible. It was added after "What was the fix for HX-1156?"
ranked a refund chunk above the ticket, mostly on the word `was`.

**Observed (2 questions only):** HX-1156 stayed 4th, and the 429 question fell
from 1st to 4th for ticket-1156.

**10 questions** (`evals/my_questions.txt`, written by Claude, not by me; run with
`uv run python -m evals.retrieval_check`), k=5:

| Method | Hit rate@5 | MRR |
|---|---|---|
| Semantic | 1.00 | 0.95 |
| Keyword, with stop list | 0.80 | 0.67 |
| Keyword, without | 0.80 | 0.80 |

**Final: removed the stop list.** It found the same questions but ranked two of
them lower. The "with" row can no longer be reproduced from the current code.

## 12. How many chunks

**Choice:** 5 chunks to the LLM. Each search hands 20 candidates to the merge
(set by Claude, not compared).

**Alternatives:** 3 (may cut off an answer spread over several sections), 10
(more noise and cost, and may lower context precision).

**Why:** room for answers spread over sections without passing on much noise.
**Not yet proven:** check against context precision in the evals.

**Known weakness of the merge:** if one search misses the right chunk, a weaker
chunk found by both can overtake it.

## 13. How strict the answer prompt is

**Choice:** facts only from the retrieved chunks; answer what they support and
say what they do not cover.

**Alternatives:** strict refusal (unhelpful on partial matches), open to general
knowledge (can invent policy).

**Why:** a user must be able to tell "Helix does not offer this" from "the
assistant did not find it".

**Known limits:** the instruction does not guarantee the model obeys, and a
faithful answer is still wrong if retrieval missed a chunk. Context recall would
show that; faithfulness and context precision may not.

## 14. Evals: DeepEval, strict faithfulness

**Choice:** DeepEval, run from `evals/harness.py`, with
`penalize_ambiguous_claims=True` for faithfulness.

**Alternatives:** Ragas, our own judge prompts, or DeepEval's default, which
passes any claim the chunks do not contradict.

**Why:** both required metrics are built in and each score comes with a reason.
The strict setting tests what the prompt promises. Checked on one example: the
unsupported claim "contact support" scored 1.0 by default and 0.5 strict.

**Limits:** the judge is the same model as the generator. Context precision does
not show missing chunks.

**First full run (2026-12-13, 50 queries, semantic, k=5):** faithfulness 0.89
(target 0.70, 8 cases below), context precision 0.88 (target 0.60, 4 below).
10 queries did not retrieve every expected document; all 50 retrieved at least
one. These failures are reported, not used to tune retrieval.

**Second judge (`gpt-6-sol`, same saved answers and chunks, `evals/rejudge.py`):**

| Judge | Faithfulness (below target) | Context precision (below target) |
|---|---|---|
| gpt-6-luna | 0.89 (8) | 0.88 (4) |
| gpt-6-sol | 0.94 (3) | 0.89 (3) |

Both pass with either judge. The `gpt-6-luna` numbers stay the headline, since
that judge was chosen first. Both judges scored the known unsupported claim 0.5
three times. In the one disagreement checked by hand (Q038), `gpt-6-luna` was
wrong: the chunk does support the claim.

**Added answer relevancy (the README asks for it) and reran the 50 queries:**
faithfulness 0.89, context precision 0.89, answer relevancy 0.997. Some low
faithfulness scores are judge errors (Q033 and Q022: the "unsupported" steps are
in the retrieved chunks), and single cases move between runs (Q042: 0.5, then 1.0).

## Open questions

- **Indentation is lost in chunks (parked).** `MarkdownHeaderTextSplitter` strips
  leading spaces, including in code blocks and nested lists. Revisit if answers
  quote broken code or flattened lists.
