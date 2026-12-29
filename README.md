# Half-lost words in Akkadian letters
Code, plans and results for the preprint *What neighbouring words add to half-lost words in Akkadian letters* (C. J. Tyrie, Verax Antiquity, December 2026).

A word on a clay tablet is often half there: some signs survive and the rest are lost. This study asks how much the whole words beside it add to the surviving signs, judged by how often a simple model agrees with the editor.

**Main result:** first guesses match the editor 64.0% of the time without the neighbouring words and 70.6% with them, a gain of 6.6 points (97.5% interval 4.3 to 9.0; 1,242 words). Most of that is familiar phrasing. This is agreement with editors, not independent restoration. Not peer reviewed, and no Assyriologist has read it.

**Read the paper:** https://doi.org/10.5281/zenodo.25744096. **This code, archived:** https://doi.org/10.5281/zenodo.25744082. Both links open the newest version.

## Run it
Python 3.13 and 4 processor cores were used; about 10 GB of memory.

```bash
pip install -r requirements.txt
```
```bash
python3 run_all.py main
```

The runs in the paper read Oracc with an earlier, longer loader. `oracc.py` replaces it here: on the same files its words and signs tables are identical, and its texts table differs only in the order of 203 rows.

`main` downloads about 340 MB from Oracc, then runs the first test and the confirming test, as scored and with the faulty words mended. `full` adds every other set of words, the five other kinds of text and the later checks, and takes several hours. Finished steps are skipped, so a run can be stopped and started again. At the end the figures are compared with `results/expected.json`.

**Oracc changes.** The files used were downloaded on 21 to 23 December 2026. Their fingerprints are in `data/corpus_sha256.txt`. A newer copy may give slightly different figures.

**The random draws are recorded, not repeated.** Which letters were for tuning, and which undamaged words we damaged and how, depended on the order of Python sets, which changes from run to run. The draws used are in `data/draws.json` (letter numbers, places and damage patterns; no text). Found while preparing this copy.

**A few words come out differently, and that is expected.** Ties among rare words at the end of the model's short list also fell by set order. This copy fixes the order, so its reruns agree with each other, but on the mended texts one word of 1,242 differs from the run in the paper: 6.8 (4.6 to 9.2) against 6.9 (4.6 to 9.3). On the undamaged words we damaged, one of 2,081 differs. So a full run reports three entries as DIFFERENT (two for `main`), and in the supplement's fair comparisons and splits of small groups the gains move by at most 0.5 points. The planned tests, and the headline of 6.6, come out the same.

## What is here
| Folder | Contents |
|---|---|
| `src/guesser/` | the model, the tests and every later check |
| `data/` | the list of Oracc projects, their fingerprints, which cuneiform signs count as the same sign, and the draws made for the study |
| `results/` | the paper's main figures, for comparison |
| `records/` | the plans written before scoring, and the checks made on the paper |
| `tests/` | small tests: `PYTHONPATH=src python3 -m pytest` |

Main files: `oracc.py` (downloads and reads Oracc's files), `breaks_confirm.py` (the confirming test), `breaks.py` and `breaks_score.py` (the first test), `split_fix.py` (the mend for a fault found after scoring), `travel.py` (five other kinds of text), `figures.py` (the main figures).

## AI use
Claude (Anthropic) wrote the code and the records under the author's direction. DeepSeek and Gemini criticised drafts of the paper. None of this is peer review.

## Licences
- **Code:** MIT (`LICENSE`).
- **Records and results:** CC BY 4.0.
- **The texts are not included.** They come from [Oracc](https://oracc.org), CC BY-SA 3.0.
- The sign list matches Unicode signs to Borger's ABZ numbers, using the class list of the Electronic Babylonian Library's sign reader (github.com/ElectronicBabylonianLiterature/cuneiform-ocr).
