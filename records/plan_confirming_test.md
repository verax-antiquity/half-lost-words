# Phase 5: do the neighbours still help on half-lost words we have not used?
**Status: signed off by the author 2026-12-29 AEST at 0528d5b. No word in this set has been scored.**

## Why
The half-lost words paper rests on a figure found after its planned test: tuned alike, neighbouring words add 6 to 7 points. This test fixes everything first and uses other words.
- **On a yes:** the paper's main claim becomes a planned one, and covers breaks with fewer whole neighbours. The stricter settings can go into the gap filler.
- **On a no:** the claim is cut to what was seen, "not confirmed" goes in the abstract, and the gap filler shows its chances without leaning on neighbours.
- **Stop:** one test, no second try, no follow-up without the author.

## Seen beforehand
- The first test's 1,335 words, and everything in the paper. The model's settings came from those letters' sister words.
- 2,400 undamaged words from 610 letters were scored for the paper; some of those letters are in this set. Their half-lost words were not scored, and nothing was tuned on them.
- Only counts have been made of the new words (`scripts/confirm_supply.py`).

## Words
Half-lost words with a dictionary form in the same collection of letters, not numbers, not in stock phrases, not used before. The 316 letters locked for the other study are left out.

| Whole neighbours | Words | Letters | In letters the first test never touched |
|---|---|---|---|
| **At least one each side, not three and three** | 2,333 | 1,021 | **1,328 words, 649 letters** |
| One side only | 6,457 | 1,738 | 4,297 |
| None | 2,937 | 1,280 | 2,299 |

**The main test uses the 1,328,** so that no letter counts twice.

## Method
As in the paper, with these changes, all fixed before scoring:
- **Neighbours stop at the nearest break or unread word:** one to three each side.
- **Both methods tuned alike,** on the paper's 900 tuning words with their neighbours cut down to the new pattern. The penalties offered go further than before, because the strictest pair was chosen last time and it sat at the edge: down to 0.00001. Choice by first guesses.
- **No neighbours:** signs, with word frequency from the corpus, the rest of the letter, the king and the place.
- **Both:** the same signs and the four context models.
- Chances are fitted on the tuning words.
- No half-lost word is learned from, and each letter and its copies are left out of the counts, as before.

## Main tests (once)
1. **Neighbours add at least 3 points** of first-guess agreement, 97.5% range (resampling letters) above zero.
2. **Of the words given 90% or more, at least 90% match the editor,** with at least 100 such words.

| Result of test 1 | We say |
|---|---|
| Pass | Confirmed on new words |
| Range reaches zero | Not confirmed |
| Range above zero, gain under 3 | Real but small; the abstract says so |

3 points, not 6: fewer neighbours should help less. **Can it find a real gain?** Judged by thinning the first study's words to 1,328: a true gain of 4.9 passes 99% of the time, 4.2 passes 95%, 3.2 passes 59%, none 0%.

**Expected:** 3 to 6 points, and a pass on test 2 with fewer words at 90%.

## Checks before scoring
1. **Dull world:** neighbours from other letters under the same king, 200 times. It may pass test 1 at most 5% of the time.
2. **Known truth:** neighbours must help on stock phrases (the 86 left out of this set), which can be filled from memory.
3. **Read** 20 random words beside the raw record, the five longest, and 20 that were dropped.
4. **What rides along:** a separate session, shown only this plan, adds to the list below.

**Rides along:** editors restore from context; the editor's marking and sign count; king, place and vocabulary; repeated phrasing; broken letters differ from whole ones; more restored words nearby; letters on favourite topics; one large volume.
**Cannot be held fixed, and will be said:** the words are ones an editor could read; the neighbours were read by the same editor.

## Secondary (no pass marks)
- All 2,333 words; the 4,297 with neighbours on one side only; the 2,299 with none, where the two methods should agree.
- **By phrasing a reader can see:** whether a run of two whole words beside the break occurs in another text (over the 2,333: 1,846 yes, 487 no).
- By number of whole neighbours; without the biggest volume; one word per letter; clear against damaged signs; names; rare words at 90%.
- The planned settings of the first study, for comparison.

## After
A pass is attacked by another separate session with the data and code before the paper is changed. **Neither session is outside review.**

## Limits stated now
Same collection, same kind of letters and often the same editors as the first test, so this is new words, not a new field. Agreement with editors, not truth.

## Written in before scoring (2026-12-29 AEST)
A separate AI session saw only this plan and listed what else rides along. The two main tests and their marks are unchanged. Nothing had been scored.

**Made exact**
- Ranges are two-sided percentile ranges from 5,000 redraws of whole letters, fixed seed. A match is the editor's dictionary form as first guess; ties go to the earlier word on the list.
- Both methods choose from the same 5 penalty pairs and 7 weights, by first guesses, then by likelihood. If the strictest pair is chosen again we use it and say so; nothing is extended.
- "No neighbours" does not know the three words each side at all, not even as vocabulary. "Both" has the same four sources, and uses the order of the words.
- Wholly or partly lost words are breaks in the training texts, never learned from.
- Test 2 is for the method with neighbours, on the 1,328 words. The method without them is shown beside it, and test 2 is not evidence for neighbours. Fewer than 100 words at 90%, or under 90% matching, is a fail; the gap filler then may not call 90% safe on such words.
- A range wholly below zero in test 1 is reported as "neighbours hurt".
- A pass means "neighbours help, best estimate X", not "at least 3 points is proven". A true gain of 3 passes about half the time.
- Letters in this set whose undamaged words were scored for the paper: the gain is also reported without them.

**Checks that stop the run:** the dull world passes more than 5% of the time (the program prints only that rate); stock phrases gain under 5 points or their 95% range reaches zero; more than 2 of 20 words read are wrongly picked.

**Added secondary checks,** run after the main tests, with marks set now:

| Rival | Check | Mark |
|---|---|---|
| Neighbours only show the letter's topic | swap in whole words from elsewhere in the same letter | true neighbours better by 2 points, range above zero |
| Imitating editors | undamaged words, damaged by us to the same patterns | 3 points, range above zero |
| Position, sender, dialect | added to the method without neighbours | gain still 3 points |
| Knowing the neighbours as vocabulary, without order | added to the method without neighbours | gain still 3 points |
| More moving parts | words with no whole neighbour | methods within 1 point |

A miss on one of these changes the wording of the claim, not the result of the main tests.


## Frozen, 2026-12-29 AEST, before scoring
- Words `confirm.pkl` sha256 96e9d64d…, settings `fit.pkl` dd038d1d…, code at 6dd7e5a.
- Chosen on 842 tuning words: penalties 0.001 for both kinds without neighbours, 0.0001 with; weight 1.0 for both. Neither is at the edge of the grid.
- **Dull world:** passes 0 of 200. **Known truth:** 86 stock-phrase words, 86.0% to 98.8%, gain 12.8 (5.8 to 20.5): met. **Reading:** 20 random, 5 longest, 20 dropped; none wrongly picked.

## Result (scored once, 2026-12-29 AEST, after commit 6479e2f)
| | No neighbours | With neighbours | Outcome |
|---|---|---|---|
| **Test 1** | 63.5% (60.8 to 66.2) | 71.2% (68.7 to 73.8) | **+7.8 points (97.5%: 5.4 to 10.2): pass** |
| **Test 2** | 363 words at 90%+, 96.7% match | 691 words at 90%+, 96.5% match (95.1 to 97.8) | **pass** |

The gain is above what we expected (3 to 6).

**Marked checks so far** (95% ranges; `src/guesser/breaks_confirm_more.py`)
- True neighbours beat other words of the same letter by 14.0 points (11.9 to 16.1) on the 1,073 words where a swap was possible: mark met. Wrong neighbours mislead, so this is not the size of what closeness adds.
- Position, sender and dialect given to the opponent: still 7.2 (5.0 to 9.3): met.
- Neighbours given to the opponent as vocabulary: still 7.4 (5.3 to 9.5): met.
- Words we damaged ourselves, and words with no whole neighbour: being built.

**No marks**
- 977 words from letters none of whose undamaged words were scored for the paper: 8.8 (6.3 to 11.2).
- Visible phrasing recurs, 1,023 words: 7.6. Does not, or only single neighbours, 305: 8.2 (4.3 to 12.1); of these, 97 with two or more words on a side: 6.2 (-1.1 to 13.3), too few to tell.
- **Rare words are again the weak spot of the 90% claim:** 85.0% of 100 where the answer is rare; where the model's own guess is rare, which a user can see, 91.4% of 93. Names 92.2% of 90.
- Positive in all ten volumes with 40 or more words (3.4 to 14.8).

**Waiting:** a separate session told to break the claim. The paper is not changed until then.

## Correction: 86 words should not have been in the test (2026-12-29 AEST)
A separate session told to break the claim found a real fault, confirmed with our own code (`src/guesser/split_fix.py`).
- **The fault:** a written word holding two dictionary words (EN-MUN, *bēlu* + *ṭābtu*) has two rows in the word table, with all its signs on the first. If signs were lost, the second row still counted as whole. So a half-lost word could have **its own second half as a "whole neighbour"**.
- **Reach here:** 78 words had their own second half, 8 more had only the second half of another broken word.

| As scored | Words | No neighbours | With | Gain (97.5%) |
|---|---|---|---|---|
| Own second half as neighbour | 78 | 56.4% | 83.3% | 26.9 (15.1 to 38.4) |
| **Without the 86** | **1,242** | **64.0%** | **70.6%** | **6.6 (4.3 to 9.0)** |

- 90% claim without them: 96.5% of 635. **Both main tests still pass by their marks,** but the figure to quote is the corrected one, as a correction made after scoring.
- The referee removed 95; we keep nine that had another whole neighbour on that side.
- The first and second studies in the paper have the same fault (55 of 1,335 words; 52 of 381 in the Assyrian legal group). All are being rebuilt with the training texts mended too.
- **Other guesser studies:** their lost words are marked correctly, but in 24 of 405 practice gaps and 39 of 848 locked gaps a hidden word's other half stands beside the gap (`scripts/split_word_reach.py`; counts only). The author signed off leaving those 39 out when the locked letters are opened.

### Rebuilt with the training texts mended too (2026-12-29 AEST)
| Correction | Words | No neighbours | With | Gain (97.5%) | At 90%+ |
|---|---|---|---|---|---|
| 86 words left out, nothing else changed (**the figure to quote**) | 1,242 | 64.0% | 70.6% | **6.6 (4.3 to 9.0)** | 96.5% of 635 |
| Texts mended, frozen settings | 1,242 | 63.8% | 70.8% | 6.9 (4.6 to 9.3) | 96.5% of 635 |
| Texts mended, settings chosen again on mended tuning words | 1,242 | 63.9% | 70.2% | 6.3 (4.0 to 8.6) | 96.6% of 593 |

Dull world 0 of 200; stock phrases 11.6 (5.6 to 18.8). Both main tests pass all three ways.

**Marked checks, on the mended texts, frozen settings (95%). All met:**
- Other words of the same letter swapped in: true neighbours better by 13.0 (10.9 to 15.1), 996 words.
- Position, sender and dialect given to the opponent: still 6.0 (3.9 to 8.0).
- Neighbours as vocabulary given to the opponent: still 6.6 (4.5 to 8.7).
- Words we damaged ourselves (2,081): 5.7 (4.3 to 7.0).
- No whole neighbour (3,152): 0.0 (-0.4 to 0.4).

**The attack session's other points, rechecked with separate code** (`src/guesser/breaks_confirm_attack.py`):
- **90% is not safe for an unfamiliar guess: right.** Where the guess is never seen beside either neighbour in another text, 83.0% of 53 match (72.2 to 92.3); otherwise 97.8% of 582. A user can see this.
- **A stronger opponent: does not shrink the gain in our version.** A learned mix of everything but the neighbours gets 63.4%, and neighbours still add 7.4 (5.3 to 9.5). The referee's own version left 5.8.
- **The copy check is blind to 188 letters** with no unbroken run of eight signs: right. Their 326 words gain 10.4 (6.2 to 15.0), the other 916 gain 5.7 (3.3 to 7.9). Some of the gain could be unnoticed copies; the claim holds without them.
- Rare guess: 90.8% of 87 at 90%+. Rare answer: 84.0% of 94.
- **One side only** (mended texts, no mark): 6,391 words, 67.8% to 72.2%, gain 4.4 (3.7 to 5.1); left only 4.4, right only 4.5; 96.2% of 3,114 at 90%+.
