"""Post hoc checks asked for by two AI referees of the half-lost words paper (records/reviews.md). Nothing is refitted on the test words, except where said.
    PYTHONPATH=src python3 -m guesser.breaks_review DIR [TRAVEL_DIR]"""
import collections, pathlib, pickle, sys
import numpy as np, pandas as pd
from guesser.breaks import SOFT
from guesser.breaks_score import band, guess, weights
from guesser.model import BACK, UNK


def rng_of(v, t, q=95, n=4000):
    g = pd.Series(np.asarray(v, float)).groupby(np.asarray(t)).agg(["sum", "size"]).values; i = np.random.default_rng(1).integers(0, len(g), (n, len(g))); m = g[i, 0].sum(1) / g[i, 1].sum(1); return "%.3f (%.3f to %.3f)" % (np.mean(v), *np.percentile(m, (50 - q / 2, 50 + q / 2)))


def first(R, how, W, soft, heat): return np.array([r["cands"][int(np.argmax(guess(r, how, W, soft, heat)))] == r["truth"] for r in R])


def cut(R, cols, rows):
    """Keep some of the four context models and one or both directions. A one-way score is doubled, because two are averaged."""
    out = []
    for r in R:
        o = dict(r)
        for k in ("ctx", "wrong"): o[k] = r[k][:, rows][:, :, cols + [4]]
        out.append(o)
    return out


def calib(p, y, t, lab):
    p = np.clip(np.asarray(p, float), 1e-6, 1 - 1e-6); y = np.asarray(y, float); b = np.clip((p * 10).astype(int), 0, 9); ece = sum(abs(p[b == k].mean() - y[b == k].mean()) * (b == k).mean() for k in range(10) if (b == k).any())
    print(f"{lab:32s} n {len(p)} | says {p.mean():.3f} matches {y.mean():.3f} | Brier {((p - y) ** 2).mean():.3f} (always the average: {y.mean() * (1 - y.mean()):.3f}) | ECE {ece:.3f} | log loss {-(y * np.log2(p) + (1 - y) * np.log2(1 - p)).mean():.3f} bits")


def bands(X, col="both"):
    for k, v in X.groupby(pd.cut(X[col + "_p"], (0, .2, .5, .7, .85, .9, .95, 1)), observed=True): print(f"   {str(k):14s} {len(v):4d} said {v[col + '_p'].mean():.2f} matched {rng_of(v[col], v.t)}")


def runs(seq, k):
    out = collections.defaultdict(set)
    for t, x in seq.items():
        for i in range(len(x) - k + 1):
            if min(x[i:i + k]) > UNK: out[tuple(x[i:i + k])].add(t)
    return out


def split(X, Z, run, k): return np.array([any(run.get(tuple(y[a:a + k]), set()) - Z["copies"][t] for a in range(max(0, i - k + 1), i + 1)) for t, i, w in zip(X.t, X.i, X.truth) for y in [Z["seq"][t][:i] + [w] + Z["seq"][t][i + 1:]]])


def main(d, trav=None):
    d = pathlib.Path(d); Z = pickle.load(open(d / "breaks.pkl", "rb")); R, U = (pickle.load(open(d / f"breaks_{p}.pkl", "rb")) for p in ("test", "tune")); W, soft, heat, es = pickle.load(open(d / "fit.pkl", "rb")); D = pd.read_pickle(d / "table_test.pkl"); R = [r for r in R if not r["stock"]]; X = D[~D.stock].reset_index(drop=True); t = X.t.values; assert [r["i"] for r in R] == X.i.tolist()
    print("weights by how often the history was seen (0, 1, 2+): whole corpus, letter, king, place\n", W.round(3), "\nheat", heat, "damaged", soft, "miss", es)
    print("\nWith ranges (95%)"); [print("  ", h, rng_of(X[h], t), "first three", rng_of(X[h + "3"], t)) for h in ("signs", "context", "both", "wrong", "nocount")]
    a = lambda x, y: rng_of(X[x].astype(float) - X[y], t); print("   both-signs", a("both", "signs"), "| wrong-signs", a("wrong", "signs"), "| nocount-both", a("nocount", "both"), "| three: both-signs", a("both3", "signs3"))
    L = set(Z["letters"]); c = collections.Counter(v for u in L for v in Z["seq"][u] if v > UNK); top = c.most_common(3); print("   always the commonest word:", round(float((X.truth == top[0][0]).mean()), 4), "| first three", round(float(X.truth.isin([v for v, _ in top]).mean()), 4)); print("   truth among candidates", round(np.mean([r["truth"] in r["cands"] for r in R]), 3), "candidates each, middle value", int(np.median([len(r["cands"]) for r in R])))
    print("\nLeaving parts out (weights refitted on the tuning words only)"); full = first(R, "both", W, soft, heat); assert (full == X.both.values).all(); al = list(range(2 * (BACK + 1))); fw, bw = al[:BACK + 1], al[BACK + 1:]
    for lab, cols, rows in (("all four", [0, 1, 2, 3], al), ("no king", [0, 1, 3], al), ("no place", [0, 1, 2], al), ("no king, no place", [0, 1], al), ("no rest of the letter", [0, 2, 3], al), ("whole corpus only", [0], al), ("forwards only", [0, 1, 2, 3], fw + fw), ("backwards only", [0, 1, 2, 3], bw + bw)):
        A, B = cut(R, cols, rows), cut(U, cols, rows); w = weights(B); f = first(A, "both", w, soft, heat); print(f"   {lab:24s} {f.mean():.3f} | over signs only {rng_of(f.astype(float) - X.signs, t)} | against all four {rng_of(f.astype(float) - full, t)}")
    print("\nHow much a damaged sign counts"); [print("  ", s, "both", round(first(R, "both", W, s, heat).mean(), 3), "signs", round(first(R, "signs", W, s, heat).mean(), 3)) for s in SOFT]
    print("Context scale"); [print("  ", h, round(first(R, "both", W, soft, h).mean(), 3)) for h in (.3, .5, .7, .85, 1.)]
    dam = np.array([any(m == 1 for _, m in r["pat"]) for r in R]); print("\nSurvivors: some marked damaged", int(dam.sum()), "gain", rng_of((X.both.astype(float) - X.signs)[dam], t[dam]), "| all clear", int((~dam).sum()), "gain", rng_of((X.both.astype(float) - X.signs)[~dam], t[~dam]))
    print("\nRepeated wording, study 1"); S1 = X
    for k in (3, 4, 5, 6):
        m = split(X, Z, runs(Z["seq"], k), k)
        for lab, q in (("found elsewhere", m), ("new phrasing", ~m)): x = X[q]; s = x[x.both_p >= .9]; print(f"   {k}-word run {lab:16s} {len(x):5d} signs {x.signs.mean():.3f} both {x.both.mean():.3f} gain {rng_of(x.both.astype(float) - x.signs, x.t)} | sure {len(s)} matched {rng_of(s.both, s.t) if len(s) else '-'}")
    print("\nHow honest are the chances?"); calib(X.both_p, X.both, t, "study 1 both"); calib(X.signs_p, X.signs, t, "study 1 signs only"); bands(X)
    lo = np.log(np.clip(X.both_p, 1e-4, .9999) / (1 - np.clip(X.both_p, 1e-4, .9999))).values; ids = np.unique(t); f = dict(zip(ids, np.random.default_rng(3).permutation(len(ids)) % 10)); f = np.array([f[u] for u in t]); p = np.zeros(len(X))
    for k in range(10):                                             # stretched with the OTHER nine tenths of the test letters: exploratory
        A = np.c_[lo, np.ones(len(lo))]; b = np.array([1., 0.]); q = f != k; y = X.both.values.astype(float)
        for _ in range(30): z = 1 / (1 + np.exp(-A[q] @ b)); b += np.linalg.solve((A[q] * (z * (1 - z))[:, None]).T @ A[q] + 1e-6 * np.eye(2), A[q].T @ (y[q] - z))
        p[f == k] = 1 / (1 + np.exp(-A[f == k] @ b))
    calib(p, X.both, t, "study 1 both, stretched"); print("   at 90% or more after stretching:", int((p >= .9).sum()), "matched", rng_of(X.both[p >= .9], t[p >= .9]), "| slope, shift", b.round(2)); print("   how many against how right:", {q: (int((X.both_p >= q).sum()), round(X.both[X.both_p >= q].mean(), 3)) for q in (.3, .5, .7, .8, .9, .95)})
    if not trav: return
    print("\nSecond study"); F = []
    for o in sorted(p for p in pathlib.Path(trav).iterdir() if (p / "table_test.pkl").exists()):
        Q = pickle.load(open(o / "breaks.pkl", "rb")); D = pd.read_pickle(o / "table_test.pkl"); x = D[~D.stock].reset_index(drop=True); x["new"] = ~split(x, Q, runs(Q["seq"], 4), 4); F.append(x); print(o.name); calib(x.both_p, x.both, x.t, "  both")
        for lab, y in (("names", x[x.name]), ("not names", x[~x.name])): print(f"   {lab:10s} {len(y):5d} signs {y.signs.mean():.3f} both {y.both.mean():.3f} gain {rng_of(y.both.astype(float) - y.signs, y.t)}")
        s = x[x.new & (x.both_p >= .9)]; print("   new phrasing, 90% or more:", len(s), rng_of(s.both, s.t) if len(s) else "-")
    x = pd.concat(F).reset_index(drop=True); print("all five"); calib(x.both_p, x.both, x.t, "  both"); bands(x); g = x.both.astype(float) - x.signs; print("   words mended net:", int(g.sum()), "of which in repeated wording", int(g[~x.new].sum())); s = x[x.new & (x.both_p >= .9)]; print("   new phrasing, 90% or more:", len(s), rng_of(s.both, s.t)); calib(x.both_p[x.new], x.both[x.new], x.t[x.new], "  new phrasing")


if __name__ == "__main__": main(*sys.argv[1:3])
