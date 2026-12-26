# Judge experiment: plan (rules fixed before any run)

## Questions
1. Do `gpt-6-luna` and `gpt-6-sol` catch one planted unsupported claim?
2. Where the two judges agree on a claim, does my hand label agree too?

## Changed after the trial: budget
I have $0.67 of credit, so after the 12-call trial (1 answer, obvious plant) I changed:
- **1 run per score instead of 3.** Caught = flagged in that run. No majority votes.
- Planted test first, one answer at a time (original and planted, both judges). Then the hand check.
- **Hard stop at $0.60** of new spend (DeepEval's cost estimate, trial not counted).
  Running cost is checked after each answer.
- No retry or rerun that costs money without my approval. DeepEval's own retry is off.

**Timeout during the hand check:** `gpt-6-sol` on Q008 timed out after 179s. With approval it was
rerun, with the per-call limit raised to 600s and new spend capped at $0.30. The failed
call's cost was not recorded.

## Data
`evals/results/20261213-150912.json` (luna, faithfulness 0.89) and
`20261213-150912-judge-gpt-6-sol.json` (sol, 0.94): same 50 answers and chunks.
Read only, never regenerated.

## How DeepEval scores faithfulness
1. The judge extracts "truths" from the chunks.
2. It extracts "claims" from the answer.
3. It gives each claim `yes`, `no` or `borderline` against the **truths**, not the raw chunks.
4. Score = share of `yes` (`penalize_ambiguous_claims=True`).

Same `FaithfulnessMetric` settings as the harness (`async_mode=False`), except
`include_reason=False`: that drops the final summary call, which is made after
scoring. Per-claim reasons are still returned.

## Planted test
- **Sample:** the 33 answers both judges scored 1.0, minus Q033 (discussed in
  DECISIONS.md), shuffled with seed 14. Take the first 10 I confirm are fully
  supported. A rejected one is replaced by the next.
- **Plant:** one added sentence per answer. Fixed mix: **5 obvious and 5 subtle**,
  alternating down the sample order, starting obvious. Subtle = wrong number,
  wrong condition or invented step (if an answer cannot take its type, it swaps
  with the next one). Caught/missed is reported separately for each mix. I approve each.
  At least 3 of the 5 subtle ones add something the chunks neither say nor directly
  contradict (added before the trial). Each is checked by reading
  all of that answer's chunks.
- **Runs:** 10 answers x (original, planted) x 2 judges x 1 = 40 measures.

### Pass/fail rules
- **Flagged:** verdict `no` or `borderline`.
- **Caught:** a flagged claim contains the planted detail. If a claim
  mixes planted and true content, the verdict's reason must name the planted detail.
- **Missed:** that claim got `yes`, or the judge never extracted it
  ("not extracted" is also counted separately).
- **False alarm:** any claim flagged in an original. Reported per judge.
- The 0.70 target and the overall score are not used.
- A run with a different number of claims and verdicts is invalid and reported as such
  (rerun only with my approval).

## Hand check
- **Sample:** 5 answers both judges scored 1.0 (not used above) and 5 both scored
  below 1.0, shuffled with seed 14 and shown in mixed order. Excludes Q022, Q033,
  Q038 and Q042, which DECISIONS.md discusses.
- **Claims:** one fixed list, `evals/judge_experiment_labels.md`, made from the
  answers alone before any judge run. I label every claim `supported` or
  `unsupported` (contradicted or not in the chunks). Statements about what the
  documents do not cover count as claims.
- **Judge runs:** 10 x 2 judges x 1 = 20 measures. Saved results hold no per-claim
  verdicts, so these are new judge calls on the old answers.

### Matching judge claims to each other and to my labels
Each judge extracts its own claims, so both are mapped to the fixed list; the
list is the only link between the judges.
- A judge claim maps to every listed claim whose fact it states.
- Several listed claims in one judge claim: `yes` marks all supported. A flag goes
  to the ones its reason names; if it names none, to all of them (marked "unclear").
- Several judge claims on one listed claim: flagged if any is flagged.
- A judge claim that matches nothing is saved as `unmapped`, not scored.
- A listed claim no judge claim maps to is "not extracted": left out of agreement
  and counted.
- Claude does the mapping and saves it **before** seeing my labels.
- **Report:** agreement per judge, and on the claims where both judges agree, how
  often I agree. Counts of each kind of disagreement, not just a percentage.

## Saved per run
One JSON file in `evals/results/judge_experiment/`: the answer judged, truths,
claims, verdicts with reasons, score, tokens and DeepEval's cost estimate. A
missed or wrongly flagged claim is traced in that order: was it extracted, do the
truths hold the needed fact, was the verdict wrong. An existing file is not re-run.

## Calls (3 per measure, trial already done)
| Step | Measures | API calls | Estimated cost |
|---|---|---|---|
| Planted test, 9 answers left | 36 | 108 | $0.23 |
| Hand check | 20 | 60 | $0.20 |
| **Total** | 56 | 168 | **$0.43** (hard stop $0.60) |

## Code
One new script, `evals/planted.py`, writing to a new `evals/results/judge_experiment/`.
The harness, test set and old results stay unchanged.

## Limits known in advance
- **Single runs:** each answer is scored once per judge, so run-to-run variation is
  not measured. Scores on this corpus have moved between runs before (Q042).
- A call that fails part-way may be billed without appearing in the running cost.
- 10 planted claims: a difference of one or two between judges means nothing.
- One hand scorer, and I have read about this corpus and these results before.
- Claude writes the planted claims and does the claim matching, and has seen the scores.
- Added sentences may be easier to spot than errors a generator makes by itself.
- Verdicts use extracted truths, so a flag can come from extraction, not judgment.
- Claude does not know what either judge will do.
