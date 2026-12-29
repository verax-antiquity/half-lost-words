"""Checks asked for by the fourth round of outside AI reviews (records/reviews.md). Post hoc, on the mended confirming test.
    PYTHONPATH=src python3 -m guesser.breaks_confirm_round4 OUT TABLES"""
import collections, pathlib, sys
import numpy as np, pandas as pd
from guesser.breaks_confirm import GRID, HEATS, context, gain, load, points, say
from guesser.breaks_review import runs
from guesser.model import UNK

g = lambda v, t, q=95: say(gain(v, t, q))


def classes(tables, seq, Z, R):
    """Word class of every place, and each dictionary word's usual class."""
    w = pd.read_parquet(f"{tables}/words.parquet", columns=["text_id", "word_index", "pos", "language"]); w = w[w.text_id.isin(seq.keys()) & w.language.fillna("").str.startswith("akk")].sort_values(["text_id", "word_index"], kind="stable"); P = {t: x.tolist() for t, x in w.pos.fillna("?").groupby(w.text_id, sort=False)}; c = collections.defaultdict(collections.Counter)
    for t, x in seq.items():
        assert len(x) == len(P[t])
        for v, p in zip(x, P[t]):
            if v > UNK: c[v][p] += 1
    return {v: k.most_common(1)[0][0] for v, k in c.items()}


def slot(R, Z, cl):
    """log chance of each candidate's class between the classes of its two neighbours. Counts leave out the letter's whole fold and its copies."""
    seq = Z["seq"]; L = [t for t in Z["letters"]]; key = lambda v: cl.get(v, "?"); out = {}
    for f in sorted({Z["fold"][r["t"]] for r in R}):
        ban = set().union(*(Z["copies"][t] for t in Z["fold"] if Z["fold"][t] == f)); T, A, B, U = (collections.defaultdict(collections.Counter) for _ in range(4))
        for t in L:
            if t in ban: continue
            x = [key(v) if v > UNK else None for v in seq[t]]
            for a, b, c in zip([None] + x, x, x[1:] + [None]):
                if b: U[0][b] += 1; A[a][b] += a is not None; B[c][b] += c is not None; T[a, c][b] += a is not None and c is not None
        n = {k: v / sum(U[0].values()) for k, v in U[0].items()}
        def p(a, c, b): u = n.get(b, 1e-5); q = [(A[a][b] + 5 * u) / (sum(A[a].values()) + 5), (B[c][b] + 5 * u) / (sum(B[c].values()) + 5)]; m = (q[0] + q[1]) / 2; return (T[a, c][b] + 5 * m) / (sum(T[a, c].values()) + 5), u
        for k, r in enumerate(R):
            if Z["fold"][r["t"]] == f: x = seq[r["t"]]; a, c = key(x[r["i"] - 1]), key(x[r["i"] + 1]); z = [p(a, c, key(v)) for v in r["cands"]]; out[k] = np.log([y[0] / y[1] for y in z])
    return [out[k] for k in range(len(R))]


def main(d, tables):
    d = pathlib.Path(d); Z = load(d, "confirm.pkl"); seq, C = Z["seq"], Z["copies"]; D = pd.read_pickle(d / "result.pkl"); R = load(d, "c_main.pkl"); F = load(d, "fit.pkl"); e = (D.both - D.none).values; t = D.t.values; assert [(r["t"], r["i"]) for r in R] == list(zip(D.t, D.i))
    print("ADDED AT 90%"); a, b = D.none_p.values >= .9, D.both_p.values >= .9
    for n, m in (("sure either way", a & b), ("only with neighbours", b & ~a), ("only without", a & ~b)): print(f"  {n:22s} {int(m.sum()):4d} with {g(D.both[m], t[m])} | without {D.none[m].mean():.3f}")
    for lo, hi in ((.9, .95), (.95, 1.01)): m = (D.both_p >= lo) & (D.both_p < hi); print(f"  given {lo} to {hi}: {int(m.sum())}", g(D.both[m], t[m]))
    print("ARE THE NEIGHBOURS CLEAR?"); clear = np.array([all(m == 0 for j in (*range(x.i - x.l, x.i), *range(x.i + 1, x.i + 1 + x.r)) for _, m in Z["signs"][x.t][j]) for x in D.itertuples()])
    for n, m in (("every neighbour used is undamaged", clear), ("some damaged", ~clear), ("undamaged, and the word's own signs clear", clear & ~D.damaged.values)): print(f"  {n:42s} {int(m.sum()):4d} add {g(e[m], t[m])}")
    print("REPEATED PHRASING"); two, three = runs(seq, 2), runs(seq, 3)
    def hit(run, k, visible): 
        o = []
        for x in D.itertuples():
            y = seq[x.t]; s = y[x.i - x.l:x.i], y[x.i + 1:x.i + 1 + x.r]; q = [*s] if visible else [s[0] + [x.truth] + s[1]]; o.append(any(run.get(tuple(z[j:j + k]), set()) - C[x.t] for z in q for j in range(len(z) - k + 1)))
        return np.array(o)
    h2, h3 = hit(two, 2, False), hit(three, 3, False)
    for n, m in (("3-word run with the answer recurs", h3), ("none does", ~h3), ("2-word run with the answer recurs", h2), ("none does", ~h2)): print(f"  {n:36s} {int(m.sum()):4d} none {D.none[m].mean():.3f} both {D.both[m].mean():.3f} add {g(e[m], t[m])}")
    print("OPPONENT TOLD THE WORD CLASS THE PLACE CALLS FOR"); cl = classes(tables, seq, Z, R); U = [r for r in load(d, "c_tune.pkl") if not r["stock"]]; su, sr = slot(U, Z, cl), slot(R, Z, cl); ok = lambda r, q: r["cands"][int(q.argmax())] == r["truth"]; best = max(((k, h, w) for k in range(len(GRID)) for h in (.5, .7, .85, 1., 1.2) for w in (0, .15, .3, .5, .7, 1.)), key=lambda z: np.mean([ok(r, points(r, "none", {**F, "none": z[:2]}) + z[2] * s) for r, s in zip(U, su)])); o = np.array([ok(r, points(r, "none", {**F, "none": best[:2]}) + best[2] * s) for r, s in zip(R, sr)], float); print("  chosen", GRID[best[0]], best[1:], "| right", round(o.mean(), 3), "| class alone adds", g(o - D.none, t), "| the words themselves still add", g(D.both.values - o, t))


if __name__ == "__main__": main(*sys.argv[1:3])
