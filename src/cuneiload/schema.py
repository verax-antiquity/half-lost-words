"""Shared schema for all adapters (PLAN.md Step 1). Column order is fixed."""
import pandas as pd

TEXTS = ["source", "project", "text_id", "designation", "language", "period", "genre",
         "subgenre", "provenience", "ruler", "date_of_origin", "sender", "recipient",
         "snapshot", "has_edition", "superseded_by", "raw"]
WORDS = ["source", "project", "text_id", "word_index", "word_ref", "line_ref", "position",
         "form", "lemma", "guideword", "pos", "sense", "norm", "language", "damage"]
SIGNS = ["source", "project", "text_id", "word_index", "sign_index", "sign_value", "sign_type",
         "damage", "flags", "utf8"]   # utf8: the cuneiform character, where the project supplies it

SIGN_TYPES = ["logogram", "syllabic", "determinative", "phonetic complement", "number", "unknown"]
DAMAGE = ["none", "damaged", "missing"]   # damaged = half-brackets, missing = square brackets (restored)

_COLS = {"texts": TEXTS, "words": WORDS, "signs": SIGNS}


def empty(name):
    return pd.DataFrame(columns=_COLS[name])


def validate(tables):
    """Raise ValueError if tables break the schema. Returns tables unchanged."""
    errs = []
    for name, cols in _COLS.items():
        df = tables.get(name)
        if df is None:
            errs.append(f"missing table {name}"); continue
        if list(df.columns) != cols:
            errs.append(f"{name}: columns {list(df.columns)} != {cols}")
    if not errs:
        s, w, t = tables["signs"], tables["words"], tables["texts"]
        bad = set(s["sign_type"].dropna()) - set(SIGN_TYPES)
        if bad: errs.append(f"signs: unknown sign_type {bad}")
        for n, df in (("words", w), ("signs", s)):
            bad = set(df["damage"].dropna()) - set(DAMAGE)
            if bad: errs.append(f"{n}: unknown damage {bad}")
        if w.duplicated(["source", "project", "text_id", "word_index"]).any(): errs.append("words: duplicate keys")
        if s.duplicated(["source", "project", "text_id", "word_index", "sign_index"]).any(): errs.append("signs: duplicate keys")
        wk = set(zip(w.text_id, w.word_index))
        if not set(zip(s.text_id, s.word_index)) <= wk: errs.append("signs: rows without a word")
        if not set(w.text_id) <= set(t.text_id): errs.append("words: text_id not in texts")
    if errs:
        raise ValueError("; ".join(errs))
    return tables


def to_parquet(tables, outdir):
    import os
    os.makedirs(outdir, exist_ok=True)
    for name, df in tables.items():
        df.to_parquet(os.path.join(outdir, f"{name}.parquet"), index=False)
