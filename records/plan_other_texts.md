# Phase 5: does the half-lost word guesser travel? (pre-registration)

**Status: signed off by the author 2026-12-27 AEST (plan at 4c270d4). Nothing below had been run at sign-off;** only the counts, from `scripts/travel_supply.py`, which looks at no answers.

## Question
On Neo-Assyrian period letters, surrounding words raised first guesses on half-lost words from 53.9% to 64.1%, and the model's 90% was honest (`docs/phase5_real_breaks_preregistration.md`).
Does the same method, **with every setting left as it was**, work on other kinds of text, other centuries and other places?

## Data: five groups never used in any gap study
Half-lost words as before: some signs lost, some left, a dictionary form from the editor, three whole words each side, no numbers.

| Group | Half-lost words | Texts with one | How it differs |
|---|---|---|---|
| Assyrian royal inscriptions | 1,648 | 291 | Same time, formal prose |
| Hellenistic legal texts | 1,198 | 329 | About 400 years later, Babylonian, very formulaic |
| Middle Babylonian period letters | 519 | 164 | About 600 years earlier, mostly written abroad |
| Assyrian legal texts | 381 | 228 | Same time, short contracts |
| Babylonian royal inscriptions | 347 | 73 | Other royal tradition |

Counts fall once stock phrases are taken out, most of all in legal texts. **A group with fewer than 150 words left is described, not tested.**

## Method
- Exactly the frozen model: same penalties, same mixing weights, same heat, same candidate list. Nothing is tuned, so there is no practice set.
- "Letters under the same king" and "from the same place" become texts **of the same group** under the same king or from the same place. The word counts for signs only are weighted to the group in the same way as they were to letters.
- Each text is guessed with itself and its copies (20% rule) left out of training. Royal inscriptions exist in many copies, so this matters most there.
- Stock phrases are counted again within the whole corpus by the same rule.

## Tests (once), for each group, outside stock phrases
1. **Context helps:** first guesses at least 5 points above signs only, with the range above zero.
2. **Honest when sure:** of the words given at least 90%, at least 90% match the editor. Needs 50 such words; otherwise "not enough to say".

Five groups, so ranges are 99%, resampling texts. **"It travels" is claimed only if test 1 passes in at least three groups and test 2 fails in none.** Every group is reported either way.

**Control:** context from another text in the same group. It must do worse than the right context.

**Secondary:** first three; honesty in bands; share of the word lost; names against other words; how many clean words of the same period the model had to learn from.

## What this cannot show
- Agreement with editors, not truth. In royal inscriptions editors often restore from copies we also hold, or hold only in print, so a match there is weaker evidence of skill.
- Not other languages. Assyrian and Babylonian are both forms of Akkadian.
- Words the editors left without a dictionary form are missing.

## Sumerian and the others
- **Sumerian:** only 207 usable half-lost words in our tables, too few and mostly rituals. Oracc's large Sumerian collection (ePSD2) would be needed, and `PLAN.md` leaves Sumerian out for now. A separate plan if this one passes.
- **Hittite, Elamite, Urartian:** almost nothing with dictionary forms in our tables. The Hittite question is parked.

## What I expect
Assyrian royal inscriptions and Hellenistic legal texts should pass test 1; both have plenty to learn from. The Middle Babylonian letters are the hard case: many were written by scribes whose own language was not Akkadian, with their own spellings. Test 2 may fail somewhere, because the honesty was fitted on Assyrian letters. **That would be a useful finding: the tool would need its chances refitted for each kind of text.**

## Cost
Under half an hour of computer time. It can run after the attention jobs finish.

## Details fixed before the test (2026-12-27 AEST)
- Code: `src/guesser/travel.py`. Run on the earlier letters it picks exactly the same 1,335 words as that study did.
- Outside stock phrases: Assyrian royal 1,573, Hellenistic legal 1,018, Middle Babylonian period letters 502, Assyrian legal 305, Babylonian royal 341. All five are above 150, so all are tested.
- Hellenistic legal texts and the older letters name no king in the catalogue, so for them the "same king" layer is simply the whole group.
- Copies left out per text: 7.9 in Hellenistic legal texts and 6.0 in Assyrian legal texts, which share long formulas; about 1 or fewer elsewhere.

## Result (2026-12-27 AEST, run once; `src/guesser/travel.py score`)
**It travels: context passes in all five groups, and honesty fails in none.** Outside stock phrases:

| Group | Words | Signs only | Context only | Both | Wrong text's context | Context adds, points (99% range) | At least 90% sure: words, agreed |
|---|---|---|---|---|---|---|---|
| Assyrian royal inscriptions | 1,573 | 51.7% | 48.3% | **76.7%** | 42.0% | 24.9 (21.9 to 27.8) | 814, 98.3% |
| Hellenistic legal | 1,018 | 12.6% | 24.1% | **40.6%** | 4.9% | 28.0 (23.4 to 32.6) | 119, 95.0% |
| Middle Babylonian period letters | 502 | 53.8% | 35.1% | **73.3%** | 44.4% | 19.5 (14.0 to 25.5) | 166, 98.2% |
| Assyrian legal | 305 | 44.9% | 42.6% | **63.6%** | 31.1% | 18.7 (11.5 to 25.9) | 121, 98.3% |
| Babylonian royal inscriptions | 341 | 57.2% | 44.9% | **76.2%** | 44.3% | 19.1 (11.3 to 26.4) | 173, 97.1% |

Below 90% it claims too little rather than too much, except in Hellenistic legal texts, where it is about right or slightly bold between 20% and 70%.

### Post hoc: how much is repeated wording? (`src/guesser/travel_checks.py`, 95% ranges)
Many passages recur in texts that share too little to count as copies. Split by whether a 4-word run through the editor's word occurs in another text (the word itself is used to decide this, so it describes the words, and is not something a user would know):

| | Words | Signs only | Both | Context adds | Sure: words, agreed |
|---|---|---|---|---|---|
| Run found elsewhere | 2,121 | 44.8% | 78.8% | 33.9 (31.8 to 36.1) | 1,101, 99.3% |
| **New phrasing** | 1,618 | 36.7% | 47.6% | 10.9 (8.8 to 13.1) | 292, 92.5% |

- **Most of the large gain is repeated wording.** On new phrasing the gain is about 11 points, close to the 10 on the first letters. It is 6 points, with a range that starts near zero, in Assyrian legal and Babylonian royal texts.
- On new phrasing the 90% claim is weakest in Babylonian royal texts (40 words, 87.5%) and rests on 5 words in Hellenistic legal texts.
- Editors know these parallels too, and restore from them, so agreement there partly shows both leaning on the same passages.
- Leaving out the five fullest texts of each group, or taking one word per text, keeps every gain above 15 points.
- **Names are hard:** in Hellenistic legal texts 23% of 637 names, against 70% of other words.

## Corrected after scoring (2026-12-29 AEST)
Some words had their own second half as a "whole neighbour" (`docs/data_traps.md`). With them out and the texts mended (`src/guesser/split_fix.py`): all five groups still pass both tests. Assyrian legal is hit hardest: 305 to 258 words, 18.7 to 16.7 points. Against a fair opponent the gains are 20.1, 23.0, 11.0, 14.7 and 15.4 points in table order (`src/guesser/travel_strict.py`). The figures above are as scored; the paper uses the corrected ones.
