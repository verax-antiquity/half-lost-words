"""Secondary checks of the confirming test, with the marks written down before scoring.   PYTHONPATH=src python3 -m guesser.breaks_confirm_more OUT"""
import collections, pathlib, sys
import json
import numpy as np, pandas as pd
from guesser.breaks_confirm import gain, load, say, table
from guesser.model import UNK


def main(d):
    d = pathlib.Path(d); g = lambda v, t: say(gain(v, t, 95)); D = pd.read_pickle(d / "result.pkl"); Z = load(d, "confirm.pkl"); line = lambda n, x: print(f"  {n:44s} {len(x):5d} | none {x.none.mean():.3f} both {x.both.mean():.3f} | add {g(x.both - x.none, x.t)} | 90%+: {int((x.both_p >= .9).sum())}, match {x.both[x.both_p >= .9].mean():.3f}")
    x = D[D.near.notna()]; print("MARKED CHECKS\n same letter's other words swapped in:", len(x), "true neighbours better by", g(x.both - x.near, x.t), "(mark 2)")
    for n, w in (("more", "position, sender, dialect added to the opponent"), ("bag", "neighbours as vocabulary added to the opponent")): print(f" {w}: opponent {D[n].mean():.3f}, still add", g(D.both - D[n], D.t), "(mark 3)")
    P = {k: table(d, k) for k in ("clean", "old", "none", "one") if (d / f"c_{k}.pkl").exists()}
    if "clean" in P: print(" words we damaged:"); line("clean (mark 3)", P["clean"])
    if "none" in P: print(" no whole neighbour (mark: within 1):"); line("none", P["none"])
    print("\nNO MARKS"); line("main", D); s = D[D.none_p >= .9]; print("  without neighbours, 90%+:", len(s), round(s.none.mean(), 3)); line("letters with no scored clean words", D[~D.scored]); draws = json.loads((pathlib.Path(__file__).parents[2] / "data/draws.json").read_text()); used = {x[0] for k in ("tuning", "fresh") for x in draws[k]["words"]}; line("  nor used for tuning, stock phrases included", D[~D.scored & ~D.t.isin(used)])
    if "old" in P: line("all 2,333", pd.concat([D, P["old"]]))
    if "one" in P: line("one side only", P["one"])
    two = collections.defaultdict(set)
    for t, s in Z["seq"].items():
        for a, b in zip(s, s[1:]):
            if min(a, b) > UNK: two[a, b].add(t)
    def rec(x, C): q = Z["seq"][x.t]; return any(two[q[j], q[j + 1]] - C[x.t] for ok, j in ((x.l >= 2, x.i - 2), (x.r >= 2, x.i + 1)) if ok)
    A = pd.concat([D] + ([P["old"]] if "old" in P else [])); k = np.array([rec(x, Z["copies"]) for x in A.itertuples()]); line("visible two-word run recurs", A[k]); line("does not recur or only single neighbours", A[~k]); long = np.maximum(A.l, A.r) >= 2; line("  two or more on a side, and new", A[~k & long.values]); line("  one each side", A[~long])
    for a in (1, 2): line(f"fewest whole neighbours {a}", D[np.minimum(D.l, D.r) == a])
    big = D.vol.value_counts().index[0]; line(f"without the biggest volume ({big})", D[D.vol != big]); line("one word per letter", D.sample(frac=1, random_state=0).drop_duplicates("t")); line("clear signs only", D[~D.damaged]); line("some damaged", D[D.damaged]); line("names", D[D.name]); line("not names", D[~D.name])
    L = set(Z["letters"]); f = collections.Counter(v for t in L for v in Z["seq"][t]); n = D.truth.map(f); line("answer rare (under 20 in the letters)", D[n < 20]); h = D.both_w.map(f); line("model's guess rare (visible)", D[h < 20]); print("volumes with 40+ words:", D.assign(e=D.both - D.none).groupby("vol").e.agg(["size", "mean"]).query("size>=40").round(3).to_dict("index"))


if __name__ == "__main__": main(sys.argv[1])
