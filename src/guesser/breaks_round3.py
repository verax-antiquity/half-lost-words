"""Checks asked for by the third round of outside AI reviews (records/reviews.md). Post hoc. Settings are chosen on the tuning words, by first guesses, for each method.
    PYTHONPATH=src python3 -m guesser.breaks_round3 STRICT_DIR REAL_DIR FRESH_DIR TABLES"""
import collections, pathlib, pickle, sys
import numpy as np, pandas as pd
from guesser.breaks_review import rng_of
from guesser.breaks_strict import GRID
from guesser.model import em

BEST = 150      # the first 150 candidates come from signs and frequency alone; the rest were added by the context models


def main(strict, real, new, tables):
    g = lambda n: pickle.load(open(pathlib.Path(strict) / n, "rb")); U, A, B = g("tune.pkl"), g("real.pkl"), g("fresh.pkl"); m = em(np.array([r["uni"][r["cands"].index(r["truth"])] for r in U if r["truth"] in r["cands"]]), np.zeros(sum(r["truth"] in r["cands"] for r in U), int))[0]
    f = {"none": lambda r, k, b: r["fits"][k] + b * np.log(r["uni"] @ m), "both": lambda r, k, b: r["fits"][k] + b * r["ctx"]}
    def hit(h, R, k, b, short=False): return np.array([r["cands"][int(np.argmax(f[h](r, k, b)[:BEST if short else None]))] == r["truth"] for r in R], float)
    G = [(k, b) for k in range(len(GRID)) for b in (.3, .5, .7, .85, 1., 1.2, 1.5)]; pn, pb = (max(G, key=lambda x: hit(h, U, *x).mean()) for h in ("none", "both")); ps = max(G, key=lambda x: hit("none", U, *x, True).mean()); T = pd.read_parquet(f"{tables}/texts.parquet"); print("settings", pn, pb, "own list", ps, "| text columns", [c for c in T.columns][:12]); vol = dict(zip(T.text_id, T.project)) if "project" in T else {}
    for lab, R, d in (("REAL", A, real), ("FRESH", B, new)):
        Z = pickle.load(open(pathlib.Path(d) / "breaks.pkl", "rb")); t = np.array([r["t"] for r in R]); n, b, own, fro = hit("none", R, *pn), hit("both", R, *pb), hit("none", R, *ps, True), hit("both", R, 0, .7); inall = np.array([r["truth"] in r["cands"] for r in R]); inshort = np.array([r["truth"] in r["cands"][:BEST] for r in R]); seen = {}
        for q in range(10):
            out = set().union(*(Z["copies"][x] for x in Z["fold"] if Z["fold"][x] == q)); c = collections.Counter(v for x in Z["seq"] if x not in out for v in x if False) if False else set().union(*(set(Z["seq"][x]) for x in Z["seq"] if x not in out)); seen[q] = c
        known = np.array([r["truth"] in seen[Z["fold"][r["t"]]] for r in R]); gain = b - n; print(f"\n{lab} {len(R)} | word never seen whole in training {1 - known.mean():.3f} | in the full list {inall.mean():.3f}, in the signs-and-frequency list {inshort.mean():.3f} | list size median {np.median([len(r['cands']) for r in R])}")
        print("  no neighbours, full list", rng_of(n, t), "| own short list", rng_of(own, t), "| both", rng_of(b, t), "\n  neighbours add: same list", rng_of(gain, t), "| each with its own list", rng_of(b - own, t), "| only where the answer is in the short list", rng_of(gain[inshort], t[inshort]), int(inshort.sum()))
        print("  where the answer is in the full list:", int(inall.sum()), "no neighbours", rng_of(n[inall], t[inall]), "both", rng_of(b[inall], t[inall]), "frozen", rng_of(fro[inall], t[inall]))
        tu = {r["t"] for r in U}; o = ~np.isin(t, list(tu)); print("  letters without tuning words:", int(o.sum()), "words;", len(set(t) & tu), "letters shared | add", rng_of(gain[o], t[o]), "| frozen over none", rng_of((fro - n)[o], t[o]))
        W = collections.defaultdict(set)
        for x, s in Z["seq"].items():
            for i in range(len(s) - 2):
                if min(s[i:i + 3]) > 1: W[tuple(s[i:i + 3])].add(x)
        def rec(r): s = Z["seq"][r["t"]]; i = r["i"]; return any(W[tuple(q)] - Z["copies"][r["t"]] for q in (s[i - 3:i], s[i + 1:i + 4]))
        y = np.array([rec(r) for r in R])
        for w, z in (("three words before or after recur", y), ("neither recurs", ~y)): print(f"  {w}: {int(z.sum())} | none {n[z].mean():.3f} both {b[z].mean():.3f} add", rng_of(gain[z], t[z]), "| frozen over none", rng_of((fro - n)[z], t[z]))
        clear = np.array([all(q != 1 for _, q in next(x[3] for x in ZZ if x[0] == r["t"] and x[1] == r["i"])) for r in R]) if (ZZ := Z["test"] if lab == "REAL" else Z["tune"]) else None
        for w, z in (("every surviving sign clear", clear), ("some damaged", ~clear)): print(f"  {w}: {int(z.sum())} add", rng_of(gain[z], t[z]))
        if vol: v = np.array([str(vol.get(x, "?")) for x in t]); print("  resampling whole volumes instead of letters:", len(set(v)), "volumes, add", rng_of(gain, v), "| frozen over none", rng_of(fro - n, v), "| volumes with 60+ words, share above zero", np.mean([gain[v == q].mean() > 0 for q in set(v) if (v == q).sum() >= 60]))


if __name__ == "__main__": main(*sys.argv[1:5])
