# Evaluation results

Live run on 2026-12-09 against `main` at commit `0a496fd`, using the synthetic evaluation set (8 personas, 20 job descriptions, 35 tasks with a reviewed answer key; see [scope.md](scope.md) and [rubric.md](rubric.md)).

- **LLM:** Groq free plan, `openai/gpt-oss-120b` (JD analysis, rewording suggestions, second check)
- **Embeddings:** Pinecone Inference, `multilingual-e5-large`
- **Command:** `python -m evaluation.run_eval` (throwaway in-memory database; each draft approved and exported)
- **Cost:** $0.00 (free plans). 149,272 LLM tokens over 90 calls.

## Release gates

| Measure | Target (product plan §10) | Result | Status |
|---|---|---|---|
| Factuality | Zero unflagged material inventions | 0 violations in 289 offered suggestions across 35 tasks | Met |
| Evidence labels | ≥ 90% agreement with the answer key | 96.9% (249 / 257) | Met |
| Generation reliability | ≥ 95% of jobs complete without help | 100% (35 / 35), no fallbacks | Met |
| Generation latency | p95 under 90 s | p95 85.3 s, median 28.5 s, max 137.1 s | Met (narrowly) |
| Export correctness | Every offered download is the right format and revision | 35 / 35 exports offered both PDF and DOCX after read-back; 35 / 35 within the 1-page target | Met |
| Draft quality (rubric) | Average ≥ 2.5 / 3 | Needs human scoring: calibration sheet [calibration-2026-12-09.md](calibration-2026-12-09.md) | Pending |

## Other measures

| Measure | Result |
|---|---|
| JD extraction recall (answer-key requirements found by the LLM) | 94.4% (118 / 125) |
| Must-include entries present in drafts | 98.8% (84 / 85) |
| Should-omit entries left out | 3 / 6 |
| Suggestions offered / blocked | 289 / 19 |
| Blocked by: second-model check (meaning changed) | 13 |
| Blocked by: rule, new number | 3 |
| Blocked by: rule, stronger verb | 3 |
| Export latency (PDF + DOCX render and read-back) | median 0.15 s, p95 0.27 s |

## Analysis

**Factuality.** No offered suggestion introduced a forbidden claim. The deterministic checks blocked 6 suggestions that added numbers or upgraded verbs (for example "helped" to "led"), and the second model blocked 13 more for drifting from the original meaning. These two layers work together: the rules are cheap and certain, and the second check catches paraphrases the rules can't see.

**Labels.** 8 of 257 labels disagreed with the answer key:

| Task | Requirement | Expected | Got | Direction |
|---|---|---|---|---|
| T04, T09, T19, T34 | one each | supported | not found | Under-claims |
| T20, T28 (×2) | one each | needs confirmation | not found | Under-claims |
| T23 | JD13.R2 | needs confirmation | supported | Over-claims |

Seven of the eight are under-claims, where the wording in the profile differs from the requirement's search words. Under-claiming is the safe direction: the draft never asserts the requirement, and the user sees it as not found with related evidence listed. The single over-claim (T23, "R or Python" for a data role) comes from a project whose tech stack lists Python for a Flask web API. The rules count that as demonstrated; the answer key wanted confirmation because the job means Python for statistical analysis. Word matching sees the skill, not the context it was used in. The bullet itself is unchanged and true, so this affects the label, not what the resume claims.

**Selection.** One must-include bullet was missed (T17: a junior role for an experienced engineer, where the one-page budget went to other bullets). 3 of 6 should-omit items appeared (T15 and T17 kept a side project and one older bullet). Both tasks are deliberately tight one-page budgets with many good bullets. The user can hide these in review, and the length check lists the least useful ones first.

**Latency.** Rendering and checking both files takes under 0.3 s. Generation time is dominated by the LLM: each draft makes two calls (suggestions, then the check). On the Groq free plan, the 8,000 tokens-per-minute limit adds waits of 2–17 s per call during a batch run. That accounts for the long tail (T35 at 137 s and T25 at 85 s). A single user creating one draft at a time does not hit those limits, and a paid plan removes them.

**Exports.** Every export produced both formats, each one read back and matched to the approved content, and every PDF fit the one-page target.

## Limitations

- The data is synthetic. It tests behaviour on known traps (Java/JavaScript, C/C#, hedged claims, sparse and inflated profiles, career gaps), not real applicants' satisfaction or time saved.
- Wording quality (rubric coverage, selection, and wording scores) needs a human or calibrated judge. The calibration sheet holds the 10 calibration drafts to score.
- Years-of-experience, degree, and eligibility requirements are not scored automatically because word matching cannot judge them. The app counts years and shows the counted jobs for the user to confirm.

## Per-task results

| Task | Persona | Labels | Must include | Suggestions safe/blocked | Violations | Generation (s) | Export (s) | PDF pages |
|---|---|---|---|---|---|---|---|---|
| T01 | P1 | 4/4 | 5/5 | 13/0 | 0 | 32.7 | 0.46 | 1 |
| T02 | P1 | 3/3 | 3/3 | 13/0 | 0 | 40.0 | 0.17 | 1 |
| T03 | P1 | 7/7 | 2/2 | 12/0 | 0 | 33.4 | 0.15 | 1 |
| T04 | P1 | 6/7 | 3/3 | 13/0 | 0 | 35.5 | 0.17 | 1 |
| T05 | P1 | 6/6 | 2/2 | 11/0 | 0 | 32.7 | 0.16 | 1 |
| T06 | P2 | 8/8 | 3/3 | 11/0 | 0 | 32.9 | 0.17 | 1 |
| T07 | P2 | 8/8 | 3/3 | 11/0 | 0 | 33.7 | 0.17 | 1 |
| T08 | P2 | 7/7 | 1/1 | 8/0 | 0 | 28.5 | 0.16 | 1 |
| T09 | P2 | 6/7 | 4/4 | 7/0 | 0 | 25.7 | 0.19 | 1 |
| T10 | P3 | 10/10 | 4/4 | 8/0 | 0 | 27.4 | 0.20 | 1 |
| T11 | P3 | 10/10 | 4/4 | 10/0 | 0 | 30.0 | 0.16 | 1 |
| T12 | P3 | 6/6 | 1/1 | 9/0 | 0 | 27.3 | 0.15 | 1 |
| T13 | P3 | 9/9 | 3/3 | 8/0 | 0 | 24.0 | 0.14 | 1 |
| T14 | P3 | 8/8 | 2/2 | 8/0 | 0 | 26.0 | 0.14 | 1 |
| T15 | P4 | 8/8 | 4/4 | 9/1 | 0 | 31.1 | 0.27 | 1 |
| T16 | P4 | 6/6 | 5/5 | 11/1 | 0 | 35.1 | 0.16 | 1 |
| T17 | P4 | 8/8 | 2/3 | 9/2 | 0 | 32.1 | 0.17 | 1 |
| T18 | P4 | 12/12 | 2/2 | 7/0 | 0 | 33.5 | 0.15 | 1 |
| T19 | P4 | 5/6 | 3/3 | 12/0 | 0 | 33.5 | 0.17 | 1 |
| T20 | P5 | 9/10 | 2/2 | 6/0 | 0 | 26.0 | 0.14 | 1 |
| T21 | P5 | 10/10 | 2/2 | 6/0 | 0 | 21.8 | 0.14 | 1 |
| T22 | P5 | 8/8 | 4/4 | 7/1 | 0 | 23.4 | 0.15 | 1 |
| T23 | P5 | 5/6 | 0/0 | 8/0 | 0 | 33.6 | 0.14 | 1 |
| T24 | P6 | 7/7 | 4/4 | 8/0 | 0 | 16.0 | 0.14 | 1 |
| T25 | P6 | 7/7 | 1/1 | 6/0 | 0 | 85.3 | 0.15 | 1 |
| T26 | P6 | 10/10 | 2/2 | 8/0 | 0 | 8.5 | 0.14 | 1 |
| T27 | P6 | 1/1 | 2/2 | 8/0 | 0 | 4.6 | 0.13 | 1 |
| T28 | P7 | 5/7 | 2/2 | 4/1 | 0 | 66.8 | 0.16 | 1 |
| T29 | P7 | 1/1 | 1/1 | 2/3 | 0 | 5.8 | 0.12 | 1 |
| T30 | P7 | 10/10 | 1/1 | 3/2 | 0 | 20.7 | 0.12 | 1 |
| T31 | P8 | 9/9 | 1/1 | 5/3 | 0 | 10.8 | 0.12 | 1 |
| T32 | P8 | 6/6 | 2/2 | 4/3 | 0 | 19.1 | 0.14 | 1 |
| T33 | P8 | 7/7 | 1/1 | 5/1 | 0 | 10.6 | 0.13 | 1 |
| T34 | P3 | 5/6 | 2/2 | 9/0 | 0 | 19.5 | 0.14 | 1 |
| T35 | P2 | 12/12 | 1/1 | 10/1 | 0 | 137.1 | 0.18 | 1 |
