# Review of the half-lost words paper (2026-12-29 AEST)
Two language models (DeepSeek first, then Gemini; pasted by the author) read `paper/half_lost_words.md` as sceptical referees. **Not peer review.** Each point was checked against the data (`src/guesser/breaks_review.py`, `breaks_vary.py`). All new checks are post hoc.

| Point | Raised by | Checked | Outcome |
|---|---|---|---|
| Run the repeated-wording split on the first study | Gemini | 3- to 6-word runs | **Right, and it matters most:** the gain on new phrasing is 7.7 points (5.1 to 10.4), not 10.2. Now in the abstract |
| "Confidence can be trusted" overreaches | both | Brier, calibration error, intervals by band | **Right:** the model is underconfident. Reworded; figures added |
| No ablations | Gemini | seven, weights refitted on tuning words | Every version keeps a gain with its interval above zero |
| King and place may leak, being inferred from content | both | left out | 8.8 points without either; the gain does not rest on them |
| Selection bias | both | counted | **Right that it must come first.** 1,261 of 25,478 (5%). Gemini's "almost 90% have no dictionary form" is wrong: it is 43% |
| Method under-described | both | - | **Right:** formulas, candidates, weights and frozen settings added |
| Are spellings weighted by type or token? | both | code | By how often they occur |
| Arbitrary penalties | both | three other settings; damaged signs hidden | Gain 8.6 to 10.4 points, 12.6 with only clear signs. **Partly right:** a stricter penalty helps signs only most, and the gain is then 8.6 |
| Exact overlap of tuning and test letters | DeepSeek | counted | 60 letters in both, 120 words; without them 10.2, already in the draft. No tested letter or copy is in its own training fold (checked) |
| "It travels" hides retrained counts | DeepSeek | code | **Right:** now says what is frozen and what is rebuilt |
| Names dominate the Hellenistic legal result | both | split in every group | **Right:** table added. The gain there is mostly on other words (15.5% to 69.6%), not names, so the reviewer's guess about copied names is not borne out |
| Wrong context does as much harm as right context does good | Gemini | interval added | **Right:** now a warning in section 5 |
| Damaged signs are read partly from context | Gemini | clear against damaged survivors | Gain in both; stated |
| AI as judge of the seven disagreements | both | - | **Right:** verdict tally removed as evidence; waits for a specialist |
| Baseline too weak; try a neural model | Gemini | not done | Stated as a limit. It needs its own signed plan |
| Commonest-word baseline | DeepSeek | first three | 2% |
| Dates are in the future | DeepSeek | - | Wrong: the dates are right |
| Joins or duplicates as outside check; an Assyriologist | both | not possible here | Stated as a limit |
| Named responsible person, licence, commit hashes | DeepSeek | - | Run record added; author and licence come with the publishing format |
| Plain words against terms | Gemini | - | Partly: "interval", "underconfident", "calibration error" now used |

## Second round (2026-12-29 AEST)
The same two models read the version narrowed after the finding gates. **Not peer review.** Checks: `src/guesser/breaks_round3.py`, post hoc.

| Point | Raised by | Checked | Outcome |
|---|---|---|---|
| Lead with the fair comparison, not 53.9 to 64.1 | DeepSeek | - | **Right.** Title, abstract and results reordered; table of claims, planned and post hoc |
| Candidate list and ranking are mixed up | DeepSeek | list with and without context; gain where the answer is on it | **Fair question; the finding holds.** 94.3% on the list; gain 6.8 when the opponent uses only its own list |
| Editor supplies answer and evidence | DeepSeek | clear against damaged signs, tuned alike | **Right as a limit, but it does not explain the gain:** 7.4 and 6.8 points; and in the clean words we chose the damage, not the editor |
| The split a user can see is the honest headline | DeepSeek | rebuilt with our own code | **Right, and it changes the reading:** 6.0 (2.8 to 9.2) where neither side recurs, 7.6 where one does. The referee session's 4.5 used other settings |
| The gain is mostly repeated wording | DeepSeek | the same | **Only on the splits that use the answer,** which also sort words by success. Now explained |
| Leave tuning letters out of the main test | DeepSeek | 1,152 words | No difference (7.2). The planned test stays as registered |
| Multilevel model | DeepSeek | whole volumes resampled | 5.5 to 8.4; ten volumes are too few for more |
| "Carries over" too strong | DeepSeek | new phrasing by group | **Right.** Now "partly"; table added |
| Move the seven disagreements out | DeepSeek | - | Done: `docs/half_lost_questions.md` |
| A new planned test should be a condition | DeepSeek | - | Stated as a limit and under "Before release"; the main figure is marked post hoc everywhere |
| Joins, duplicates or photographs as truth | DeepSeek | - | Not possible here yet |
| "Only 6 in Assyrian legal and Babylonian royal" has no table | Gemini | rerun | **Right.** Table added |
| 900 against 842 tuning words | Gemini | - | **Right.** Explained |
| Number of referees unclear; section 8 out of order; interval wording; paths in the text; signs never conflict, in Limits | Gemini | - | **Right.** All mended |

## Check against the saved results (2026-12-29 AEST)
A separate session recomputed about 300 figures. **Not peer review.** Both planned tests reproduce; the split-word fault is gone from every mended set (its code finds it in the old ones). We rechecked the main points with our own code; all held.

| Found | Outcome |
|---|---|
| "Never scored before" row included tuning letters: 803 words, not 900 | Mended: 7.7 |
| Damaged-by-us words presented as new | Mended: said to be seen before |
| Method: same-letter model uses one word of history; weights go by words known, not times seen | Mended |
| Main figure is the "left out" version, not mended | Three kinds of figure now named |
| Opponent's own 90% result promised but missing (97.1% of 339) | Added: test 2 is not evidence for neighbours |
| First study's settings on the new words missing | Added: gain only 1.0 (-1.2 to 3.4) |
| 90% claim weaker on damaged-by-us words (93.6%) | Added |
| Chances too high from 50% to 95% | Added, and in section 5 |
| "New surroundings do no worse" too strong | Mended: too few to tell |
| "Not merely imitation of editors" too strong | Softened |
| 87% before scoring was 86%; 1.2 against 63.6%; plan commits; interval labels | Mended |
| 136 locked letters in the first test; line jumps; four answers that are not readings | Added |

Not checked: section 7 (no network), and the attack session's own 5.8, for which no output was saved.

## Third round by the outside models (2026-12-29 AEST)
DeepSeek and Gemini, pasted by the author, on the version built around the confirming test. **Not peer review.** Checks: `src/guesser/breaks_confirm_round4.py`, post hoc.

| Point | Raised by | Checked | Outcome |
|---|---|---|---|
| The gain is mostly recurring phrases, and the abstract hides it | both | split by runs of three and two words | **Right.** 9.6 where a three-word run recurs, 2.9 (0.2 to 5.7) where none does. Now in bold in the abstract |
| "Whole" neighbours may be the editor's own guesses | DeepSeek | clear against damaged neighbours | **Fair question; not the explanation:** 8.7 with undamaged neighbours, 5.0 with damaged. Choice of reading stays a limit |
| Opponent knows no word classes | Gemini | classes of both neighbours given to it | **Fair question; adds 0.7.** The words still add 6.2 |
| Gain falls to 1.0 with the first settings, missing from the abstract | Gemini | - | **Right.** Added, with the reason: settings were frozen beforehand |
| 90 to 95% matches only 88% | DeepSeek | - | **Right.** Advice now starts at 95% |
| 6.6 is a correction, not the planned figure | both | - | **Right.** 7.8 and 6.6 both in the abstract and table |
| How good are the words added at 90%? | Gemini | 312 words | 95.8% (93.6 to 97.8) |
| 0.0 without neighbours only checks the program | Gemini | - | **Right.** Said so |
| Damaged-by-us words were seen before | Gemini | - | Already said; table label kept |
| "Treat 90% as about 80%" too firm for 53 words | Gemini | - | **Right.** Softened |
| Per-group new phrasing only against the easy opponent | Gemini | five groups | Added: 2.9 to 8.3, one range reaching zero |
| Unsaved 5.8 should go | Gemini | - | Removed |
| 1,105/1,094, 842, 2,081/2,080, joined intervals, 6.6 against 6.9 | both | first two counted | Explained |
| Pythia, Ithaca, Aeneas, CuneiRestore, Voinea | both | looked up | Added. CuneiRestore is open and close to us. Voinea is on Sumerian, not built for Akkadian |
| EvaCun best 22.1% or 26.9%, not 21% | DeepSeek | overview, table 5 | No change: the overview gives 0.21 |
| 7.8 against 71.2 - 63.5 and the like | both | - | Rounding |
