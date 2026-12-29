"""Mends a fault found by a referee session on 2026-12-29: one written word with two dictionary words (EN-MUN: belu + tabtu) has two rows, all signs on the first.
When its signs were lost, the second row still counted as a whole word, so a half-lost word could have its own second half as a "whole neighbour".
Here second halves of damaged words become breaks, and words whose own second half stood next to them are dropped or lose that neighbour.
    PYTHONPATH=src python3 -m guesser.split_fix study TABLES IN_DIR OUT_DIR | confirm TABLES IN_DIR OUT_DIR"""
import collections, pathlib, pickle, sys
import pandas as pd
from guesser.model import BREAK, UNK

NEAR = 3


def seconds(T, seq):
    """Places that are second halves: text -> set of positions."""
    w = pd.read_parquet(f"{T}/words.parquet", columns=["text_id", "word_index", "word_ref", "language"]); w = w[w.language.fillna("").str.startswith("akk")].sort_values(["text_id", "word_index"], kind="stable"); w["k"] = w.groupby("text_id").cumcount(); n = w.groupby("text_id").size(); assert all(len(seq[t]) == n[t] for t in seq); s = w[w.word_ref.notna() & w.duplicated(["text_id", "word_ref"])]; return s.groupby("text_id").k.agg(set).to_dict()


def mend(T, Z):
    S = seconds(T, Z["seq"]); seq, n = {}, 0
    for t, x in Z["seq"].items():
        y = list(x)
        for i in sorted(S.get(t, ())):
            assert not Z["signs"][t][i]
            if y[i - 1] == BREAK and y[i] != BREAK: y[i] = BREAK; n += 1
        seq[t] = y
    print("second halves turned into breaks:", n, "of", sum(map(len, S.values()))); return seq, S


def study(T, src, out):
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True); Z = pickle.load(open(pathlib.Path(src) / "breaks.pkl", "rb")); Z["seq"], S = mend(T, Z)
    def ok(r): t, i = r[:2]; x = Z["seq"][t]; return i + 1 not in S.get(t, ()) and min(x[i - NEAR:i] + x[i + 1:i + 1 + NEAR]) > UNK
    for k in ("test", "tune"):
        if k in Z: a = Z[k]; Z[k] = [r for r in a if ok(r)]; print(k, len(a), "->", len(Z[k]))
    pickle.dump(Z, open(out / "breaks.pkl", "wb"))


def confirm(T, src, out):
    from guesser.breaks_confirm import side
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True); Z = pickle.load(open(pathlib.Path(src) / "confirm.pkl", "rb")); Z["seq"], S = mend(T, Z); new = collections.defaultdict(list); used = {}
    for k, R in Z["sets"].items():
        for r in R:
            x, i = Z["seq"][r["t"]], r["i"]; a, b = min(r["l"], side(x, i, -1)), 0 if i + 1 in S.get(r["t"], ()) else min(r["r"], side(x, i, 1)); kind = k
            if k in ("main", "old") and min(a, b) == 0 or k == "one" and a + b == 0: kind = "none" if a + b == 0 else "one"
            elif k in ("tune", "clean") and min(a, b) == 0: kind = "dropped"
            new[kind].append({**r, "l": a, "r": b, "was": k})
    print({k: (len(R), len(new[k])) for k, R in Z["sets"].items()}, "dropped", len(new.pop("dropped", []))); Z["sets"] = dict(new); pickle.dump(Z, open(out / "confirm.pkl", "wb"))


if __name__ == "__main__": {"study": study, "confirm": confirm}[sys.argv[1]](*sys.argv[2:])
