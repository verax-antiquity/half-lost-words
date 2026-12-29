"""Post hoc checks on the travel result.   PYTHONPATH=src python3 -m guesser.travel_checks DIR"""
import collections, pathlib, pickle, sys
import numpy as np, pandas as pd
from guesser.model import UNK
from guesser.travel import GROUPS


def gain(X): g = (X.both.astype(float) - X.signs).groupby(X.t).agg(["sum", "size"]).values; i = np.random.default_rng(1).integers(0, len(g), (4000, len(g))); m = g[i, 0].sum(1) / g[i, 1].sum(1); return f"{X.both.mean() - X.signs.mean():.3f} ({np.percentile(m, 2.5):.3f} to {np.percentile(m, 97.5):.3f})"


def line(n, X): s = X[X.both_p >= .9]; print(f"  {n:34s} {len(X):5d} signs {X.signs.mean():.3f} both {X.both.mean():.3f} gain {gain(X)} | sure {len(s)}, agree {s.both.mean():.3f}")


def main(d):
    d = pathlib.Path(d); Z = pickle.load(open(d / "assyrian_royal" / "breaks.pkl", "rb")); seq = Z["seq"]; run = collections.defaultdict(set)
    for t, x in seq.items():
        for i in range(len(x) - 3):
            if min(x[i:i + 4]) > UNK: run[tuple(x[i:i + 4])].add(t)
    F = []
    for g in GROUPS:
        C = pickle.load(open(d / g / "breaks.pkl", "rb"))["copies"]; D = pd.read_pickle(d / g / "table_test.pkl"); X = D[~D.stock].copy()
        def seen(t, i, w): x = seq[t]; x = x[:i] + [w] + x[i + 1:]; return any(run.get(tuple(x[a:a + 4]), set()) - C[t] for a in range(max(0, i - 3), i + 1))
        X["seen"] = [seen(t, i, w) for t, i, w in zip(X.t, X.i, X.truth)]; F.append(X); print(g); line("4-word run found elsewhere", X[X.seen]); line("no such run: new phrasing", X[~X.seen]); line("one word per text", X.groupby("t").head(1)); big = X.t.value_counts(); print("   most words from one text:", int(big.iloc[0])); line("without the five fullest texts", X[~X.t.isin(big.index[:5])]); line("not names", X[~X.name]); line("names", X[X.name])
    print("all five"); X = pd.concat(F); line("all", X); line("4-word run found elsewhere", X[X.seen]); line("new phrasing", X[~X.seen])


if __name__ == "__main__": main(sys.argv[1])
