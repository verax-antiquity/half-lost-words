"""Do stricter penalties, given to both sides alike, change what the neighbours add? Checks a referee's finding with separate code (records/gates.md). Post hoc.
    PYTHONPATH=src python3 -m guesser.breaks_strict fit DIR part OUT | score FITDIR REAL FRESH OUT"""
import collections, os, pathlib, pickle, sys
from multiprocessing import Pool
import numpy as np
from guesser import breaks
from guesser.breaks_review import rng_of, runs, split
from guesser.breaks_score import band, context
from guesser.model import UNK, em

GRID = ((.01, .05), (.001, .01), (.001, .001), (.0001, .0001))


def one(a):
    d, part, f = a; d = pathlib.Path(d); Z = pickle.load(open(d / "breaks.pkl", "rb")); R = pickle.load(open(d / f"breaks_{part}.pkl", "rb")); R = [r for r in R if Z["fold"][r["t"]] == f and not r["stock"]]; out = set().union(*(Z["copies"][t] for t in Z["fold"] if Z["fold"][t] == f)); need = {v for r in R for v in r["cands"]}; S = collections.defaultdict(collections.Counter)
    for t, x in Z["seq"].items():
        if t not in out:
            for v, q in zip(x, Z["signs"][t]):
                if v in need and q: S[v][tuple(u for u, _ in q)] += 1
    res = []
    for r in R:
        pat = r["pat"]; F = np.zeros((len(GRID), len(r["cands"])))
        for k, (h, s) in enumerate(GRID):
            breaks.HARD = h; memo = {}
            for j, v in enumerate(r["cands"]):
                m = sum(S[v].values())
                for sp, c in S[v].items():
                    if sp not in memo: memo[sp] = .98 * breaks.fits(sp, pat, s, True) + .02 * breaks.fits(sp, pat, s, False)
                    F[k, j] += c * memo[sp] / m
        o = {x: r[x] for x in ("t", "i", "truth", "cands", "freq", "uni", "name")}; o["fits"] = np.log(F + 1e-9); o["lex"] = r["ctx"]; res.append(o)
    return res


def fit(d, part, out):
    W, soft, heat, _ = pickle.load(open(pathlib.Path(FIT) / "fit.pkl", "rb"))
    with Pool(2) as p: R = [x for f in range(0, breaks.FOLDS) for x in []] + [x for y in p.imap_unordered(one, [(d, part, f) for f in range(breaks.FOLDS)]) for x in y]
    for r in R: r["ctx"] = context(r.pop("lex"), W)
    pickle.dump(R, open(out, "wb")); print(part, len(R))


def score(folder, real, new):
    g = lambda n: pickle.load(open(pathlib.Path(folder) / n, "rb")); U, A, B = g("tune.pkl"), g("real.pkl"), g("fresh.pkl"); X = np.array([r["uni"][r["cands"].index(r["truth"])] for r in U if r["truth"] in r["cands"]]); m = em(X, np.zeros(len(X), int))[0]
    f = {"none": lambda r, k, b: r["fits"][k] + b * np.log(r["uni"] @ m), "both": lambda r, k, b: r["fits"][k] + b * r["ctx"]}; hit = lambda h, R, k, b: np.array([r["cands"][int(np.argmax(f[h](r, k, b)))] == r["truth"] for r in R], float)
    def like(h, k, b):
        t = 0
        for r in U:
            if r["truth"] in r["cands"]: x = f[h](r, k, b); t += x[r["cands"].index(r["truth"])] - np.logaddexp.reduce(x)
        return t
    G = [(k, b) for k in range(len(GRID)) for b in (.3, .5, .7, .85, 1., 1.2, 1.5)]; pick = {}
    for h in f: pick[h, "accuracy"] = max(G, key=lambda x: hit(h, U, *x).mean()); pick[h, "likelihood"] = max(G, key=lambda x: like(h, *x))
    print({k: (GRID[a], b) for k, (a, b) in pick.items()})
    for lab, R, d in (("REAL", A, real), ("FRESH", B, new)):
        import pandas as pd
        t = np.array([r["t"] for r in R]); Z = pickle.load(open(pathlib.Path(d) / "breaks.pkl", "rb")); D = pd.DataFrame(dict(t=t, i=[r["i"] for r in R], truth=[r["truth"] for r in R])); new4, new3 = (~split(D, Z, runs(Z["seq"], k), k) for k in (4, 3)); fro = hit("both", R, 0, .7); print("\n" + lab, len(R), "frozen both", rng_of(fro, t))
        for how in ("accuracy", "likelihood"):
            n, b = hit("none", R, *pick["none", how]), hit("both", R, *pick["both", how]); print(f"  chosen by {how}: no neighbours {rng_of(n, t)} | both {rng_of(b, t)}\n     neighbours add, like for like {rng_of(b - n, t)} | frozen both over this baseline {rng_of(fro - n, t)}")
            for x, w in (("no 4-word run elsewhere", new4), ("no 3-word run elsewhere", new3)): print(f"     {x} ({int(w.sum())}): like for like {rng_of((b - n)[w], t[w])} | frozen {rng_of((fro - n)[w], t[w])}")


FIT = os.environ.get("FIRST_FIT", "work/br")          # the first test's frozen settings
if __name__ == "__main__": {"fit": fit, "score": score}[sys.argv[1]](*sys.argv[2:])
