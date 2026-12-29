"""Half-lost words through the finding gates (records/gates.md). Post hoc, except that settings stay as frozen.
    PYTHONPATH=src python3 -m guesser.breaks_gates fresh TABLES OLD_PREP WHOLE SIGNS OUT DRAWS | build DIR OUT part | score DIR OUT_REAL OUT_FRESH"""
import os, pathlib, pickle, shutil, sys, tempfile
from multiprocessing import Pool
import numpy as np, pandas as pd
from guesser import breaks
from guesser.breaks_review import calib, rng_of, runs, split
from guesser.breaks_score import band, context, guess
from guesser.model import em


def fresh(T, old, whole, signs, out, draws):
    """Clean words from letters that supplied neither tuning words nor locked test letters, damaged in the shapes of real half-lost words."""
    out = pathlib.Path(out); out.mkdir(exist_ok=True); W = pickle.load(open(whole, "rb")); P = pickle.load(open(old, "rb")); used = set(W["part"]); W["part"] = {t: "tune" for t in P["letters"] if t not in used}
    f = out / "whole_fresh.pkl"; pickle.dump({"part": W["part"]}, open(f, "wb")); breaks.prep(T, old, f, signs, out, draws, "fresh", 2400); Z = pickle.load(open(out / "breaks.pkl", "rb")); assert not {r[0] for r in Z["tune"]} & used; print("fresh clean words", len(Z["tune"]), "letters", len({r[0] for r in Z["tune"]}), "| none used for tuning or locked")


def build(src, out, part):
    out = pathlib.Path(out); out.mkdir(exist_ok=True); breaks.EXTRA = pickle.load(open(pathlib.Path(FIT) / "fit.pkl", "rb"))[0]
    if not (out / "breaks.pkl").exists(): shutil.copy(pathlib.Path(src) / "breaks.pkl", out)
    with Pool(3) as p: R = [x for y in p.imap_unordered(breaks.job, [(out, f, part) for f in range(breaks.FOLDS)]) for x in y]
    pickle.dump(R, open(out / f"breaks_{part}.pkl", "wb")); print(part, len(R), "among candidates", round(float(np.mean([r["truth"] in r["cands"] for r in R])), 3))


def score(old, real, new, prepf):
    W, soft, heat, es = pickle.load(open(pathlib.Path(FIT) / "fit.pkl", "rb")); get = lambda d, p: [r for r in pickle.load(open(pathlib.Path(d) / f"breaks_{p}.pkl", "rb"))]; U = get(real, "tune"); vol = pickle.load(open(prepf, "rb"))["vol"]
    def logfit(r, sf): c = breaks.SOFT.index(sf); return np.log(.98 * r["fit"][:, c] + .02 * r["fit"][:, c + len(breaks.SOFT)] + 1e-7)
    X = np.array([r["uni"][r["cands"].index(r["truth"])] for r in U if r["truth"] in r["cands"]]); m = em(X, np.zeros(len(X), int))[0]
    def signs(r, sf, b): return logfit(r, sf) + b * np.log(r["freq"] + 1e-7)
    def meta(r, sf, b): return logfit(r, sf) + b * np.log(r["uni"] @ m)
    def both(r): return logfit(r, soft) + heat * context(r["ctx"], W)
    top = lambda f, R: np.array([r["cands"][int(np.argmax(f(r)))] == r["truth"] for r in R], float); V = [r for r in U if not r["stock"]]; grid = [(a, b) for a in breaks.SOFT for b in (.3, .5, .7, 1., 1.3)]
    bs = max(grid, key=lambda g: top(lambda r: signs(r, *g), V).mean()); bm = max(grid, key=lambda g: top(lambda r: meta(r, *g), V).mean()); print("set on the tuning words: signs only", bs, "| signs + who, where and this letter's words, no neighbours", bm, "weights corpus, letter, king, place", m.round(2))
    for lab, d, part in (("REAL half-lost words", real, "test"), ("FRESH clean words", new, "tune")):
        R = [r for r in get(d, part) if not r["stock"]]; t = [r["t"] for r in R]; Z = pickle.load(open(pathlib.Path(d) / "breaks.pkl", "rb")); F = {"signs, frozen": top(lambda r: signs(r, soft, 1), R), "signs, best tuned": top(lambda r: signs(r, *bs), R), "no neighbours, best tuned": top(lambda r: meta(r, *bm), R), "both, frozen": top(both, R)}; B = F["both, frozen"]; print("\n" + lab, len(R), "words,", len(set(t)), "letters")
        for k, v in F.items(): print(f"  {k:28s} {rng_of(v, t)}" + ("" if v is B else f" | neighbours add {rng_of(B - v, t)}"))
        print("   gain over frozen signs, resampling volumes", rng_of(B - F["signs, frozen"], [vol.get(x, "?") for x in t]), "| 97.5%", rng_of(B - F["signs, frozen"], t, 97.5)); D = pd.DataFrame(dict(t=t, i=[r["i"] for r in R], truth=[r["truth"] for r in R], both=B, name=[r["name"] for r in R], left=[sum(q != 2 for _, q in r["pat"]) for r in R])); q = [guess(r, "both", W, soft, heat).max() for r in R]; D["p"] = [x * (1 - es[band(x)]) for x in q]; h = D[D.p >= .9]; print("   90% sure or more:", len(h), "match", rng_of(h.both, h.t)); calib(D.p, D.both, t, "   chances"); n = ~split(D, Z, runs(Z["seq"], 4), 4)
        for k, v in F.items():
            if v is not B: print(f"   new phrasing {int(n.sum())}: over {k:28s} {rng_of((B - v)[n], np.array(t)[n])} | repeated {rng_of((B - v)[~n], np.array(t)[~n])}")
        h = D[(D.p >= .9) & n]; print("   new phrasing, 90% sure:", len(h), rng_of(h.both, h.t)); print("   answer only from clean, by class: names", rng_of((B - F["signs, frozen"])[D.name.values], D.t[D.name]), "| rest", rng_of((B - F["signs, frozen"])[~D.name.values], D.t[~D.name]))
        s = np.array([[r["cands"][int(np.argmax(logfit(r, soft) + heat * x))] == r["truth"] for x in r["swaps"]] for r in R], float); g = np.random.default_rng(3); G, ok = [], 0; tt = pd.factorize(pd.Series(t))[0]; T = tt.max() + 1
        for _ in range(200):
            e = s[np.arange(len(R)), g.integers(0, 4, len(R))] - F["signs, frozen"]; S, N = np.bincount(tt, e, T), np.bincount(tt, minlength=T); i = g.integers(0, T, (300, T)); lo = np.percentile(S[i].sum(1) / N[i].sum(1), 1.25); G.append(e.mean()); ok += e.mean() >= .05 and lo > 0
        print("   dull world (neighbours from other letters under the same king), 200 runs: gain", np.round([np.mean(G), min(G), max(G)], 3), "| passes", ok / 200, flush=True)


FIT = os.environ.get("FIRST_FIT", "work/br")          # the first test's frozen settings
if __name__ == "__main__": {"fresh": fresh, "build": build, "score": score}[sys.argv[1]](*sys.argv[2:])
