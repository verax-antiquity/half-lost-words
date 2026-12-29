# Finding gates: half-lost words (2026-12-29 AEST)
Card: `findings/half_lost_words.json`. All AI readings, not peer review; all checks post hoc.

| Gate | Outcome |
|---|---|
| Start, run | Open. 200 dull worlds, none passed. A design-only session named imitation of editors and a weak baseline as the top rivals |
| Believe | **Open, for a narrower claim.** A separate session with the data was told to break it. Its main finding was confirmed with separate code |
| Write | **Open** since the fault was looked for in the neural comparisons and not found there. Not peer review; the author decides on release |

**How the claim shrank:** 10.2 points (planned test) -> 7 against a better opponent -> 6 to 7 when both sides are tuned alike, with the pre-registered model itself only about 2 ahead of a good method without neighbours.

| Referee's point | Our check (`src/guesser/breaks_strict.py`) | Outcome |
|---|---|---|
| Baseline still weak: penalties too lenient (its 61.2 to 62.0%) | 62.3 to 62.5% | **Right** |
| Tuned alike, neighbours add 6 to 7 | 6.2 to 7.1 real, 7.1 to 7.7 clean | Right |
| New phrasing: 3 to 4 (4-word), about nothing (3-word) | 2.7 to 4.0; 0.7 to 2.2 | Right |
| Five groups' gains too high | its code read, not rewritten | Accepted, marked as its figures |
| 90% sure is unsafe for rare words | not rerun | Accepted, marked |
| No leaks; not a few words, senders, volumes | not rerun | Noted |
| 144 of the 316 locked letters supplied 301 of the 1,261 words | - | **To be disclosed** when the locked letters are opened. No neural model saw them |

**The fault in general:** the opponent was tuned less carefully than our own model.
**Where else it might sit:** the simple model in the neural comparisons also had untuned allowances for clues. Checked: tuning them changes little and the mix keeps its lead (last section of `docs/phase5_head_start_preregistration.md`).

**For the gap filler:** with stricter penalties the same model reaches 69% instead of 64% here. That needs a new plan and fresh words before it is claimed or used.

## Second card: the confirming test (`findings/half_lost_confirm.json`, 2026-12-29 AEST)
Planned, scored once. A separate session then attacked it. Every point below was rechecked with our own code (`src/guesser/split_fix.py`, `breaks_confirm_attack.py`).

| Referee's point | Outcome |
|---|---|
| Some words had their own second half as a neighbour | **Right, and the worst fault so far.** 86 words out, texts mended, everything rebuilt: 7.8 became 6.6 (4.3 to 9.0). Both tests still pass |
| 90% unsafe where the guess is never seen beside a neighbour | **Right:** 83.0% of 53. Now in the abstract |
| Stronger opponent leaves less | Not in our version (7.4); its 5.8 is reported too |
| Copy check blind to very broken letters | **Right:** 10.4 there, 5.7 elsewhere. Stated as a limit |

**Spread:** the first study and all five other groups had the same fault and are rebuilt. In the neural studies 39 of 848 locked gaps are affected and will be left out (signed off).
**The first card's figures are replaced:** tuned alike 5.7 to 6.3, was 6.2 to 7.1; planned 9.6, was 10.2.
