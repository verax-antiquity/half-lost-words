"""Post hoc: rebuild the half-lost word test with other fixed choices. Settings fitted on the tuning words stay as frozen.
    PYTHONPATH=src python3 -m guesser.breaks_vary DIR same|hard=.001|hard=.05|soft=.02|hidden"""
import pathlib, pickle, sys, tempfile
from multiprocessing import Pool
import numpy as np
from guesser import breaks, breaks_score
from guesser.breaks_review import rng_of


def main(d, how):
    d = pathlib.Path(d); W, soft, heat, _ = pickle.load(open(d / "fit.pkl", "rb")); k, _, v = how.partition("="); src = d
    if k == "hard": breaks.HARD = float(v)
    if k == "soft": breaks.SOFT = breaks_score.SOFT = (float(v), .2, .5); soft = float(v)
    if k == "hidden":                                              # signs marked damaged count as lost; words with no clear sign left are dropped
        Z = pickle.load(open(d / "breaks.pkl", "rb")); Z["test"] = [r[:3] + (tuple((u, 2 if m else 0) for u, m in r[3]),) + r[4:] for r in Z["test"] if any(m == 0 for _, m in r[3])]; src = pathlib.Path(tempfile.mkdtemp(dir=d)); pickle.dump(Z, open(src / "breaks.pkl", "wb")); del Z
    with Pool(2) as p: R = [r for y in p.imap_unordered(breaks.job, [(src, f, "test") for f in range(breaks.FOLDS)]) for r in y if not r["stock"]]
    f = {h: np.array([r["cands"][int(np.argmax(breaks_score.guess(r, h, W, soft, heat)))] == r["truth"] for r in R], float) for h in ("signs", "both")}; t = [r["t"] for r in R]
    print(how, len(R), "words | signs", rng_of(f["signs"], t), "| both", rng_of(f["both"], t), "| gain", rng_of(f["both"] - f["signs"], t), flush=True)


if __name__ == "__main__": main(*sys.argv[1:3])
