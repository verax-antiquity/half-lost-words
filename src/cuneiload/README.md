# cuneiload

Loads cuneiform corpora from [Oracc](https://oracc.museum.upenn.edu) into three tidy tables (pandas DataFrames, also written as Parquet):

| table | one row per | main columns |
|---|---|---|
| `texts` | tablet | project, text_id, designation, period, genre, provenience, ruler, sender, recipient, snapshot (Oracc build date) |
| `words` | written word | line_ref, form (transliteration), lemma, guideword, pos, norm (normalised Akkadian), language, damage |
| `signs` | sign | sign_value, sign_type (logogram / syllabic / determinative / phonetic complement / number / unknown), damage, flags, utf8 (the cuneiform character) |

The full column lists are in `schema.py`.

## Install
```bash
pip install cuneiload
```

## Use
```python
from cuneiload import oracc, text

oracc.list_projects()                                # projects Oracc offers for download
t = oracc.load(["rinap/rinap4", "saao/saa01"])        # downloads and caches the zips
t["words"].head()

text.plain_text(t, "P224395")                         # transliteration, one line per tablet line
text.plain_text(t, "P224395", field="norm")           # normalised Akkadian ("lemma" for dictionary forms)
text.to_conllu(t, "words.conllu")                     # CoNLL-U, one sentence per tablet line
oracc.glossary("saao/saa01")                          # headwords and every spelling, with counts
oracc.versions(t)                                     # Oracc build date per project, to cite with results
```

Command line:
```bash
cuneiload list
cuneiload load rinap/rinap4 saao/saa01 --out tables/
cuneiload conllu saao/saa01 --out saa01.conllu
cuneiload glossary saao/saa01
```

Zips are cached in `data/oracc/` (set `CUNEILOAD_CACHE` or `--cache` to change this) and read in place. Use **sub-project** names (`rinap/rinap4`, `saao/saa01`): umbrella zips can have empty texts. If a download is blocked, put the zip in the cache yourself and pass `--no-download` (`download_missing=False` in Python).

## What the loader decides for you
- **Sign types** come from Oracc's own markup of each word (its `gdl` node), not from capital letters. Broken signs (`x`) are `unknown`.
- **Damage:** `missing` = restored by the editor (square brackets); `damaged` = partly preserved (half brackets). A word takes its worst sign.
- **Sign flags:** `?` queried, `*` collated, `!` emended.
- **One written word with two lemmas** (e.g. `{LU₂}EN.NAM` = *bēl pīhāti* "governor") gives two `words` rows with the same `word_ref`; the signs attach to the first row only.
- **Tablets in more than one project** are kept once: the first project in your list that has words for the tablet wins. Pass `keep_shared=True` to `load` to keep every copy.
- **SAAo letters edited in two volumes:** the later edition is kept, and the earlier one has `texts.superseded_by` set (`keep_superseded=True` keeps both).
- **Catalogue-only projects** (texts listed with no edition) give `texts` rows with `has_edition = False` and no words.
- Ambiguous lemmatisations: the first choice is kept.

## Not included
- **Translations.** They are not in Oracc's JSON downloads, and their licence is unclear (the data files say CC0, while the web pages say CC BY-SA 3.0).
- **Other corpora** (CDLI, eBL, Zenodo CoNLL-U sets): planned as separate adapters.

## Code licence
Apache License 2.0 (see `LICENSE`).

## Data licence
Oracc project data is published by each project. Check the `license` field in each project's `metadata.json`, and cite the project and its build date (`oracc.versions`).

## Extras
`spelling.py` (word spelling classes) and `labels.py` (broad genres, place-name merging, bilingual flags) hold rules chosen for one research project. They are included but are not part of the stable interface.
