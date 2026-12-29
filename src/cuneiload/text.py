"""Plain-text views of loaded tables, and export to CoNLL-U."""
import pandas as pd

FIELDS = {"form": "form", "lemma": "lemma", "norm": "norm"}


def lines(tables, text_id, field="form", missing="_", project=None):
    """One text as [(line_label, 'word word ...')], in the editors' order.
    field: 'form' (transliteration), 'lemma' (dictionary forms) or 'norm' (normalised Akkadian).
    If the text was loaded from several projects (keep_shared=True), give project; else the first is used."""
    w = tables["words"]; w = w[w.text_id == text_id]
    if len(w): w = w[w.project == (project or w.project.iloc[0])]
    w = w.sort_values("word_index")
    w = w[~(w.word_ref.notna() & w.duplicated("word_ref"))]   # one row per written word
    out = []
    for lab, g in w.groupby("line_ref", sort=False, dropna=False):
        out.append((lab, " ".join(x if isinstance(x, str) and x else missing for x in g[FIELDS[field]])))
    return out


def plain_text(tables, text_id, field="form", missing="_", project=None):
    """One text as a string, one line per tablet line."""
    return "\n".join(s for _, s in lines(tables, text_id, field, missing, project))


def to_conllu(tables, path, text_ids=None):
    """Write words as CoNLL-U, one sentence per tablet line (Akkadian has no punctuation, so lines are the
    only units the data gives). FORM = transliteration, LEMMA = dictionary form, XPOS = Oracc's part of
    speech; UPOS, syntax and features are left empty ('_'). MISC holds guideword, normalisation and damage."""
    w = tables["words"]
    if text_ids is not None: w = w[w.text_id.isin(set(text_ids))]
    w = w.sort_values(["project", "text_id", "word_index"])
    w = w[~(w.word_ref.notna() & w.duplicated(["project", "text_id", "word_ref"]))]
    multi = w.groupby("text_id").project.nunique().gt(1).any()   # copies from several projects
    clean = lambda x: "_" if not isinstance(x, str) or not x else x.replace(" ", "_")
    with open(path, "w", encoding="utf-8") as f:
        for (proj, tid, lab), g in w.groupby(["project", "text_id", "line_ref"], sort=False, dropna=False):
            pre = proj.replace("/", "-") + ":" if multi else ""
            f.write(f"# sent_id = {pre}{tid}.{clean(lab)}\n")
            for i, r in enumerate(g.itertuples(), 1):
                misc = "|".join(f"{k}={clean(v)}" for k, v in (("Gw", r.guideword), ("Norm", r.norm), ("Damage", r.damage))
                                if isinstance(v, str) and v)
                f.write("\t".join([str(i), clean(r.form), clean(r.lemma), "_", clean(r.pos), "_", "_", "_", "_",
                                   misc or "_"]) + "\n")
            f.write("\n")
    return path
