# Phase 5: the gap guesser on real broken words (pre-registration)

**Status: signed off by the author 2026-12-27 AEST (plan at 2db93f5). Nothing below had been run at sign-off;** only counts of what is available.

## Question
On words that are really half lost on the clay, how often does our simple model with clues reach the same word as the editor, and when it is sure, is it to be trusted?

## Why this is different
So far we made the gaps ourselves, in clean text. Here the damage is real: some signs of the word survive, the rest are gone, and an editor has suggested the whole word.
**The editor's word is not the truth.** It is an expert's reading, made with context, parallels and sometimes a look at the tablet. So we measure **agreement with experts**, not correctness.

## Data
Neo-Assyrian letters (SAAo). Half-lost words with a dictionary form from the editor, and whole words around them:

| Whole words needed each side | Half-lost words | Letters |
|---|---|---|
| 2 | 2,235 | 979 |
| **3 (used here)** | **1,167** | **636** |
| 6 | 190 | 151 |

On average 43% of the signs in half-lost words are gone. Numbers are left out.

## The guesser
The layered simple model (edges, rest of the letter, king and place) with clues, `src/guesser/clues.py`. Changes for real breaks:
- **Clues:** every surviving sign in its place, not only the first or last, and the editor's count of signs. A sign marked damaged but readable counts as half a clue: it lowers a word that disagrees, without ruling it out.
- **Training:** the letter itself and its copies are left out, by rebuilding the model ten times. All half-lost and restored words are treated as breaks in training, so the model never learns from editors' restorations.
- **Candidates:** every dictionary word with a spelling in the training texts that could fit.
- How much a damaged sign counts, and how the chances are scaled, are set on **clean** words from the attention study's tuning letters, with signs hidden in the same pattern as real half-lost words. No half-lost word is used for tuning.

## Compared with
| Method | What it shows |
|---|---|
| **Signs only** | The commonest word that fits the surviving signs. No context |
| **Context only** | The words around it. No signs |
| **Both** | Our guesser |
| **Both, wrong letter** | Signs from the word, context from another letter. Must do no better than signs only |

## Test (once, outside stock phrases)
- **Primary:** Both against Signs only, share of first guesses equal to the editor's word. Pass: at least 5 points better, 95% range (resampling letters) above zero.
- **Second primary, trust:** when it gives its first guess 90% or more, it agrees with the editor at least 90% of the time, on at least 100 words.
  Ranges are 97.5% because there are two.
- **Secondary:** first three; by share of the word lost; names apart; words with one sign left; stock phrases.

## The exciting part: where it disagrees
Every word where the model is at least 90% sure of something **other** than the editor's word goes on a list. A fresh Claude session, not told which is which, sorts 50 at most into: same word under another dictionary form; the editor's clearly better; the model's clearly better; can't tell.
Most will probably be the model's mistakes. Any left standing are **questions for an Assyriologist**, never called corrections.

## A page to look at
If the trust test passes: a private page showing 20 letters with their broken words, the surviving signs, the model's top three with chances, and the editor's word hidden until clicked. If it fails, no page.

## Limits
- Editors and model share habits: both lean on common phrases. Agreement can be shared bias.
- Where the editor saw no answer, there is no dictionary form (10,933 half-lost words), so the hardest cases are left out and the score flatters us.
- The dictionary form is predicted, not the exact spelling.
- "How many signs are missing" is itself the editor's estimate, and for a restored word it fits the editor's answer. **This leaks a little.** The result is also given without the count.

## Cost
This machine, well under an hour. No outside model.

## Progress, before the test (2026-12-27 AEST)
- **Count corrected:** 1,335 half-lost words in 682 letters, 1,261 of them outside stock phrases. The plan's 1,167 left out neighbours with no sign record.
- **Tuning:** 900 clean words in 145 letters, damaged by us in the shapes of real half-lost words. Outside stock phrases (842): signs only 55% right first time, context only 22%, both 64%, both with the wrong letter's context 41%. When 90% sure (215 words), right 99.5%.
- **Frozen:** a damaged sign that disagrees multiplies a word's chance by 0.05, a clear one by 0.01; context scale 0.7.
- **Found in tuning:** the wrong letter's context does **worse** than signs only, since it is given full weight. That meets the plan's control.

## Result (2026-12-27 AEST, run once; `src/guesser/breaks.py`, `breaks_score.py`)
**Both tests pass.** 1,261 half-lost words in 640 letters, outside stock phrases. "Right" means the same dictionary word as the editor's.

| Method | First guess | First three |
|---|---|---|
| Signs only | 53.9% | 67.1% |
| Context only | 22.1% | 32.6% |
| **Both** | **64.1%** | **76.1%** |
| Both, wrong letter's context | 42.7% | 60.2% |
| Both, without the editor's sign count | 62.6% | 73.1% |

1. **Context adds 10.2 points** over signs only (97.5% range 7.6 to 12.7; 5 needed).
2. **Trust:** when 90% sure or more (339 words, 27%), it agrees with the editor 97.9% of the time (90% needed, on at least 100 words).

| It said | Words | Agreed |
|---|---|---|
| up to 20% | 339 | 22% |
| 20–50% | 272 | 47% |
| 50–70% | 149 | 81% |
| 70–85% | 111 | 93% |
| 85–90% | 51 | 96% |
| 90–95% | 73 | 95% |
| over 95% | 266 | 99% |

It is too modest in the middle, not too bold.
- More than two thirds of the word lost (65 words): signs only 32%, both 51%. One sign left (451): 43% and 63%. Names (187): 46% and 60%. Stock phrases (74): 88% and 100%.
- The wrong letter's context does much worse than signs only, because the model trusts it fully.
- The gain does not rest on the editor's sign count, which could leak the answer: without it, still 62.6%.

**It measures agreement with editors, not truth.**

## Where it was sure and disagreed (7 words)
A fresh Claude session, not told which word was whose, compared each pair (an AI reading, not an expert's).

| Letter | Editor | Model | Verdict |
|---|---|---|---|
| SAA 01 100 | *mātu* "land" | *Mat-Aššur* "Assyria" | Same thing under another heading |
| SAA 13 181 | *māru* "son", heading for a name | *Bit-Dakkuri* | Much the same: the man or tribe of Dakkuru |
| SAA 18 200 | *izuzzu* "stand" | *ušuzzāyu* | Editor |
| SAA 17 153 | *māru*, first half of "messenger" | *qīpu* "representative" | Editor |
| SAA 01 188 | *sahāru* "return" | *issurri* "perhaps" | Editor |
| SAA 19 094 | *Nergal-ašared* | *Inurta-ilaʾi* | Editor |
| **SAA 17 034** | *kīnu*, "I am loyal" | *anāku* "I" | **Can't tell.** One lost first sign decides it |

So one real question for an Assyriologist: SAA 17 034, [*ki*]-*na-ku* or [*a*]-*na-ku*? The editor may have seen traces our data does not record.
A private page for the author shows 20 words: 19 drawn at random and this one.

## Corrected after scoring (2026-12-29 AEST)
Some words had their own second half as a "whole neighbour" (`docs/data_traps.md`). With them out and the texts mended (`src/guesser/split_fix.py`): 1,206 words, 54.0% to 63.6%, +9.6 (97.5%: 7.0 to 12.3); 98.8% of 322 at 90%+. Both tests still pass. Against a fair opponent the gain is 5.7 to 6.3. The figures above are as scored; the paper uses the corrected ones.
