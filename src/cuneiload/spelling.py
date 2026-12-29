"""Word-level spelling class from the signs table (for comparison with the v0 glossary numbers).

Classes: logographic / logo-syllabic / syllabic, or None if the word has no
readable logogram or syllabic sign. Determinatives and numbers are ignored;
phonetic complements count as syllabic (same as v0).
`logo_tail` marks logo-syllabic words made of one logogram run followed only by
syllabic signs (e.g. EN-ia, DI-mu): recorded both ways, see PLAN.md Step 2.
"""
import pandas as pd

PROPER = {"PN", "DN", "GN", "RN", "SN", "TN", "WN", "MN", "EN", "ON", "FN", "QN", "AN", "CN", "LN", "YN"}


def classify_words(words, signs, rules="v1"):
    """rules="v1" (signed off at gate 2, 2026-12-22; "v0" kept for comparison): a number sign inside a word that
    also has logograms or syllabic signs counts as a word-sign (e.g. {LU₂}03-šu₂ tašlīšu, ŠU.2)."""
    keep = ["logogram", "syllabic", "phonetic complement"]
    if rules == "v1":
        other = signs[signs.sign_type.isin(keep)][["text_id", "word_index"]].drop_duplicates()
        nums = signs[signs.sign_type.eq("number")].merge(other, on=["text_id", "word_index"])
        s = pd.concat([signs[signs.sign_type.isin(keep)], nums.assign(sign_type="logogram")])
    else:
        s = signs[signs.sign_type.isin(keep)].copy()
    s["L"] = s.sign_type.eq("logogram")
    s = s.sort_values(["text_id", "word_index", "sign_index"])
    def one(seq):
        seq = list(seq)
        if all(seq): return ("logographic", False)
        if not any(seq): return ("syllabic", False)
        first_syl = seq.index(False)
        return ("logo-syllabic", seq[0] and not any(seq[first_syl:]))
    g = s.groupby(["text_id", "word_index"])["L"].apply(one)
    out = words.merge(pd.DataFrame(g.tolist(), index=g.index, columns=["spelling", "logo_tail"]).reset_index(),
                      on=["text_id", "word_index"], how="left")
    return out


DITTO = {"KI.MIN", "MIN"}   # ditto marks lemmatised as words


def countable(words, rules="v1"):
    """Akkadian, lemmatised, not a proper noun or number: the population v0 counts.
    Second lemmas of one written word (same word_ref) are dropped, so each written word counts once."""
    words = words[~(words.word_ref.notna() & words.duplicated(["text_id", "word_ref"]))]
    keep = (words.language.fillna("").str.startswith("akk") & words.lemma.notna()
            & ~words.pos.isin(PROPER | {"n"}))
    if rules == "v1":   # gate 2 (R2): ditto marks are not words
        keep &= ~words.lemma.isin(DITTO)
    return words[keep]


FORMULA_LEMMAS = {"bēlu", "ardu", "šulmu"}      # "my lord", "your servant", "good health" in letter openings
PLURAL_MARKERS = {"MEŠ", "HI.A", "HI", "A₂"}


def features(cw, signs, texts=None):
    """Per-word spelling features, each counted on its own (PLAN.md Step 3, owner 2026-12-22):
    number_sign   - a number sign used inside a word with other signs ({LU₂}03-šu₂, ŠU.2)
    digit_numeral - a number word (pos NU) written with number signs (01-en) rather than spelled (iš-ten₂)
    formula       - letter greeting words (bēlu / ardu / šulmu) written with a word-sign
    plural_only   - mixed only because of a plural marker (MEŠ / HI.A) on a spelled word
    logo_tail     - from classify_words
    """
    key = ["text_id", "word_index"]
    has_num = set(map(tuple, signs.loc[signs.sign_type.eq("number"), key].drop_duplicates().values))
    other = set(map(tuple, signs.loc[signs.sign_type.isin(["logogram", "syllabic", "phonetic complement"]), key]
                    .drop_duplicates().values))
    logos = (signs[signs.sign_type.eq("logogram")].groupby(key).sign_value
             .apply(lambda x: {v.split("@")[0].split("~")[0] for v in x}))
    k = list(zip(cw.text_id, cw.word_index))
    out = cw.copy()
    out["number_sign"] = [x in has_num and x in other for x in k]
    out["digit_numeral"] = out.pos.eq("NU") & pd.Series([x in has_num for x in k], index=out.index)
    out["plural_only"] = [sp == "logo-syllabic" and isinstance(logos.get(x), set) and logos.get(x) <= PLURAL_MARKERS
                          for sp, x in zip(out.spelling, k)]
    if texts is not None and "genre" not in out:
        out = out.merge(texts[["text_id", "genre"]].drop_duplicates("text_id"), on="text_id", how="left")
    letter = out.get("genre", pd.Series("", index=out.index)).fillna("").str.contains("Letter")
    out["formula"] = letter & out.lemma.isin(FORMULA_LEMMAS) & out.spelling.isin(["logographic", "logo-syllabic"])
    return out
