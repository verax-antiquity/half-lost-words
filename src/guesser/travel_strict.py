"""The five other kinds of text against the fair opponent: settings carried over from the letters' tuning words. Post hoc.
    PYTHONPATH=src python3 -m guesser.travel_strict TUNE.pkl TRAVEL_DIR   (needs breaks_strict fit TRAVEL_DIR/<group> test TRAVEL_DIR/<group>/strict.pkl)"""
import pathlib, pickle, sys
import numpy as np, pandas as pd
from guesser.breaks_review import rng_of, runs, split
from guesser.breaks_strict import GRID
from guesser.model import em
from guesser.travel import GROUPS


def main(tune, d):
    d = pathlib.Path(d); U = pickle.load(open(tune, "rb")); I = [r for r in U if r["truth"] in r["cands"]]; m = em(np.array([r["uni"][r["cands"].index(r["truth"])] for r in I]), np.zeros(len(I), int))[0]; f = {"none": lambda r, k, b: r["fits"][k] + b * np.log(r["uni"] @ m), "both": lambda r, k, b: r["fits"][k] + b * r["ctx"]}
    hit = lambda h, R, k, b: np.array([r["cands"][int(np.argmax(f[h](r, k, b)))] == r["truth"] for r in R], float); G = [(k, b) for k in range(len(GRID)) for b in (.3, .5, .7, .85, 1., 1.2, 1.5)]; pick = {h: max(G, key=lambda x: hit(h, U, *x).mean()) for h in f}; print({h: (GRID[k], b) for h, (k, b) in pick.items()}); A = []
    for g in GROUPS:
        R = pickle.load(open(d / g / "strict.pkl", "rb")); Z = pickle.load(open(d / g / "breaks.pkl", "rb")); D = pd.DataFrame(dict(t=[r["t"] for r in R], i=[r["i"] for r in R], truth=[r["truth"] for r in R])); D["none"], D["both"] = hit("none", R, *pick["none"]), hit("both", R, *pick["both"])
        for k in (3, 4): D[f"new{k}"] = ~split(D, Z, runs(Z["seq"], k), k)
        A.append(D); print(f"{g:18s} {len(D)} none {D.none.mean():.3f} both {D.both.mean():.3f} add", rng_of(D.both - D.none, D.t))
    D = pd.concat(A)
    for lab, x in (("all five", D), ("no 4-word run elsewhere", D[D.new4]), ("no 3-word run elsewhere", D[D.new3])): print(f"{lab:24s} {len(x)} add", rng_of(x.both - x.none, x.t))


if __name__ == "__main__": main(*sys.argv[1:3])
