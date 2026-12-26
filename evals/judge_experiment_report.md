# Faithfulness judge experiment: results

**Questions:** (1) Do `gpt-6-luna` and `gpt-6-sol` catch a planted unsupported claim?
(2) Where the two judges agree, do they agree with hand scoring?

**Answers in short:** (1) Yes, both caught 10 of 10. (2) Mostly, but **this experiment cannot
show it independently**: the labels for most claims were made with help from another AI, and
all three `unsupported` labels are among them.

## Setup
DeepEval 4.3.7 `FaithfulnessMetric`, `penalize_ambiguous_claims=True`, run on saved answers
and retrieved chunks (`results/20261213-150912.json`). One run per score. Rules were fixed
beforehand in `judge_experiment_plan.md`.

## 1. Planted claims
One unsupported sentence added to each of 10 answers that both judges had scored 1.0.
Does not use the hand labels.

| | `gpt-6-luna` | `gpt-6-sol` |
|---|---|---|
| Obvious caught | 5/5 | 5/5 |
| Subtle caught | 5/5 | 5/5 |
| Originals with a false alarm | 2/10 | 1/10 |

## 2. Hand labels
### How the labels were made
Labelled in chat, one answer at a time, without seeing the judges' verdicts.

| Answers (chat order) | Claims | Another AI's role |
|---|---|---|
| 1, 2, 4 (Q003, Q008, Q021) | 6 | none reported |
| 3, 5, 7 (Q017, Q015, Q025) | 17 | asked after the labeller's own answer |
| 6 (Q043) | 6 | it found the relevant lines |
| 8, 9, 10 (Q045, Q049, Q047) | 44 | labeller saw its opinion first, then confirmed |

So agreement on answers 8-10 is not agreement with independent human judgment. It partly
compares one AI's opinion with another's.

### Results
| | All 10 | Answers 1-7 | Answers 8-10 |
|---|---|---|---|
| Claims (`S` / `U`) | 73 (70 / 3) | 29 (29 / 0) | 44 (41 / 3) |
| luna agrees with label | 62/73 (85%) | 25/29 (86%) | 37/44 (84%) |
| sol agrees with label | 55/67 (82%) | 22/27 (81%) | 33/40 (83%) |
| luna: `U` labels flagged | 2/3 | none to flag | 2/3 |
| sol: `U` labels flagged | 1/2 | none to flag | 1/2 |
| luna: `S` labels flagged | 10 | 4 | 6 |
| sol: `S` labels flagged | 11 | 5 | 6 |
| Not extracted, luna / sol | 0 / 6 | 0 / 2 | 0 / 4 |
| Judges agree with each other | 58/67 | 21/27 | 37/40 |
| Label matches where judges agree | 52/58 (90%) | 20/21 (95%) | 32/37 (86%) |

- **Answers 1-7 only test false alarms.** They have no `U` label, so they say nothing about
  whether a judge catches unsupported claims. They include Q043, where the AI located lines.
- **Marking everything `S` beats both judges:** 70/73 overall, 29/29 and 41/44 by group.
- The groups differ in answer length and difficulty, so the gap between them does not measure
  the effect of the AI's help.

## Why some true claims were flagged
The judge first extracts "truths" from the chunks and checks claims against those. These were
checked against the chunk text and the saved truths, so they do not depend on the labels:

- Q047: neither judge's truths kept the `kubectl` or `psql` commands. Commands that appear
  word for word in the chunks were flagged.
- Q043 (luna): the truths lost "schedule regular exports to your own storage".

## Limits
- **Labels not independent** (see above). This is the main limit on question 2.
- **Three `U` labels**, too few to say how well either judge spots real unsupported claims.
- **One run per score** (budget), so run-to-run variation is not measured.
- **10 planted claims:** cannot separate the judges. Equal results do not mean equal judges.
- **Planted claims are easy to isolate:** each was a separate added sentence.
- **Claude** wrote the planted claims and the claim list, matched judge claims to the list
  knowing which judge wrote each, and reformatted the chunks in chat after seeing verdicts.
- **Strict setting:** most planted catches were `borderline`. At DeepEval's default, luna
  would have caught 2/10 and sol 4/10 (worked out after the run, not planned).
- A call that timed out was probably billed but is not in the recorded cost ($0.35).

## Reproduce (no API calls)
`uv run python evals/judge_compare.py` recomputes section 2 from
`judge_experiment_labels.md` and `judge_mapping.json`. Per-run truths, claims and verdicts
are in `results/judge_experiment/`.

## To answer question 2 properly
Label claims from answers not used here, with no AI help and including more unsupported ones,
then run both judges on those answers (new API calls). Relabelling these 73 would not be
independent, because the results have now been seen.
