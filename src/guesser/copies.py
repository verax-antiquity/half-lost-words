"""Texts as runs of signs, for finding copies. Signs written alike share one label (data/sign_labels.json)."""
import numpy as np, pandas as pd

UNCLEAR, OTHER, GAP = 0, 1, 2          # unclear; a sign outside the labels; a break


def editions(tables, lab, vocab):
    """{text_id: (labels, undamaged?)} in reading order; numbers are OTHER, breaks are GAP."""
    s = pd.read_parquet(f"{tables}/signs.parquet", columns=["text_id", "word_index", "sign_index", "sign_value", "utf8", "damage"])
    s = s.sort_values(["text_id", "word_index", "sign_index"], kind="stable"); v = s.sign_value.str.lower(); u = s.utf8.fillna("")
    ok = ~u.isin(["", "x", "X"]); g = pd.DataFrame({"v": v[ok], "u": u[ok]}).value_counts().reset_index(name="n")
    top = g.drop_duplicates("v").set_index("v"); m = top.u[top.n / g.groupby("v").n.sum().reindex(top.index) >= .95]
    u = u.where(ok, v.map(m)).fillna(""); miss = ((s.damage == "missing") | v.isin(["x", "...", "o"])).values; whole = (s.damage == "none").values; out = {}
    split = {x: ([vocab[lab[x]]] if x in lab else [vocab[lab[c]] if c in lab else OTHER for c in x]) or [OTHER] for x in u.unique()}; u = u.values; ids = s.text_id.values
    cut = np.flatnonzero(np.r_[True, ids[1:] != ids[:-1], True])
    for a, b in zip(cut[:-1], cut[1:]):
        q, w = [], []
        for i in range(a, b):
            if miss[i]:
                if not q or q[-1] != GAP: q.append(GAP); w.append(False)
            else: q += split[u[i]]; w += [bool(whole[i])] * len(split[u[i]])
        out[ids[a]] = (np.array(q, np.int32), np.array(w))
    return out


def runs(e, k):
    """All k-sign runs without breaks or other signs."""
    e = [int(x) for x in e]; return [tuple(e[i:i + k]) for i in range(len(e) - k + 1) if min(e[i:i + k]) > GAP]
