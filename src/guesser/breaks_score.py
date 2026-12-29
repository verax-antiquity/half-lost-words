"""Tune on clean words with copied damage, then score the real half-lost words once.   PYTHONPATH=src python3 -m guesser.breaks_score tune|test DIR"""
import pathlib, pickle, sys
import numpy as np, pandas as pd
from guesser.breaks import SOFT
from guesser.model import em

HEATS, BANDS, KEEP = (.5, .7, .85, 1., 1.2), (.3, .5, .7, .85, .95), (.005, .01, .02, .05, .1, .15, .2, .3, .4, .5, .65, .8, .95); BINS = (.5, .7, .85, .9, .95)


def weights(R):
    A = np.concatenate([r["ctx"][r["cands"].index(r["truth"])] for r in R if r["truth"] in r["cands"]]); return em(A[:, :-1], A[:, -1].astype(int))


def context(A, W): b = A[:, :, -1].astype(int); return np.log((A[:, :, :-1] * W[b]).sum(-1)).sum(1) / 2


def guess(r, how, W, soft, heat):
    """Chances over the candidates. how: signs, context, both, wrong, nocount."""
    col = SOFT.index(soft) + (len(SOFT) if how == "nocount" else 0); fit = np.log(.98 * r["fit"][:, col] + .02 * r["fit"][:, SOFT.index(soft) + len(SOFT)] + 1e-7)
    x = fit + np.log(r["freq"] + 1e-7) if how == "signs" else context(r["ctx"], W) * heat if how == "context" else context(r["wrong"] if how == "wrong" else r["ctx"], W) * heat + fit; x = np.exp(x - x.max()); return x / x.sum()


def band(p): return int(np.searchsorted(BANDS, p))


def main(part, d):
    d = pathlib.Path(d); R = pickle.load(open(d / f"breaks_{part}.pkl", "rb"))
    if part == "tune":
        W = weights(R); best = None
        for soft in SOFT:
            for heat in HEATS:
                Q = [guess(r, "both", W, soft, heat) for r in R]; b = np.array([band(q.max()) for q in Q]); p = np.array([q[r["cands"].index(r["truth"])] if r["truth"] in r["cands"] else 0 for q, r in zip(Q, R)]); tot, es = 0, []
                for k in range(len(BANDS) + 1): z = p[b == k]; v, e = max((np.log2((1 - e) * z + e / 6000).sum(), e) for e in KEEP) if len(z) else (0, .3); tot += v; es.append(e)
                if best is None or tot > best[0]: best = tot, soft, heat, es
        pickle.dump((W, *best[1:]), open(d / "fit.pkl", "wb")); print("damaged sign", best[1], "heat", best[2], "miss by band", best[3], "\nweights base, letter, king, place", W.round(2).tolist())
    elif (d / "result.csv").exists(): sys.exit("The test has been scored once already.")
    W, soft, heat, es = pickle.load(open(d / "fit.pkl", "rb")); T = []
    for r in R:
        o = dict(t=r["t"], i=r["i"], stock=r["stock"], name=r["name"], lost=np.mean([m == 2 for _, m in r["pat"]]), left=sum(m != 2 for _, m in r["pat"]), truth=r["truth"])
        for h in ("signs", "context", "both", "wrong", "nocount"): q = guess(r, h, W, soft, heat); z = np.argsort(-q); k = [r["cands"][j] for j in z[:3]]; o |= {h: k[0] == r["truth"], h + "3": r["truth"] in k, h + "_w": k[0], h + "_p": q[z[0]] * (1 - es[band(q[z[0]])])}; o[h + "_top"] = [(r["cands"][j], round(float(q[j]), 3)) for j in z[:3]]
        T.append(o)
    D = pd.DataFrame(T); D.to_pickle(d / f"table_{part}.pkl"); D.drop(columns=[c for c in D if c.endswith("_top")]).to_csv(d / ("result.csv" if part == "test" else "tuned.csv"), index=False); H = ("signs", "context", "both", "wrong", "nocount")
    for lab, X in (("outside stock phrases", D[~D.stock]), ("in stock phrases", D[D.stock])):
        if len(X): print("\n" + lab, len(X), "words,", X.t.nunique(), "letters | first", {h: round(X[h].mean(), 3) for h in H}, "| first three", {h: round(X[h + "3"].mean(), 3) for h in H})
    X = D[~D.stock]; g = (X.both.astype(float) - X.signs).groupby(X.t).agg(["sum", "size"]).values; i = np.random.default_rng(0).integers(0, len(g), (5000, len(g))); m = g[i, 0].sum(1) / g[i, 1].sum(1); lo, hi = np.percentile(m, (1.25, 98.75)); gain = g[:, 0].sum() / g[:, 1].sum()
    print("both minus signs %.3f (97.5%% range %.3f to %.3f)" % (gain, lo, hi), "PASS" if gain >= .05 and lo > 0 else "FAIL"); s = X[X.both_p >= .9]; print("sure (90%+):", len(s), "words, agree", round(s.both.mean(), 3), "PASS" if len(s) >= 100 and s.both.mean() >= .9 else "FAIL")
    print(X.groupby(pd.cut(X.both_p, (0, .2) + BINS + (1,))).agg(words=("both", "size"), said=("both_p", "mean"), agreed=("both", "mean")).round(2).to_string()); print("names", X[X.name][["signs", "both"]].mean().round(3).to_dict(), int(X.name.sum()), "| others", X[~X.name][["signs", "both"]].mean().round(3).to_dict())
    print(X.groupby(pd.cut(X.lost, (0, .34, .5, .67, 1)))[["signs", "context", "both"]].mean().round(2).assign(n=X.groupby(pd.cut(X.lost, (0, .34, .5, .67, 1))).size()).to_string()); print("one sign left", X[X.left == 1][["signs", "both"]].mean().round(3).to_dict(), int((X.left == 1).sum()))


if __name__ == "__main__": main(*sys.argv[1:3])
