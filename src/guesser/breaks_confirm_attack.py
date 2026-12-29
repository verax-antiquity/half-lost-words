"""Rechecks, with separate code, of what the attack session found on the confirming test. Post hoc.   PYTHONPATH=src python3 -m guesser.breaks_confirm_attack OUT SIGNS.pkl"""
import collections, pathlib, pickle, sys
import numpy as np, pandas as pd
from guesser.breaks_confirm import gain, load, say
from guesser.model import UNK

g = lambda v, t: say(gain(v, t, 95))


def feats(r): return np.column_stack([r["fits"].T, np.log(r["uni"] + 1e-9), np.log(r["bag"] + 1e-9), np.log(r["more"] + 1e-9)])


def logit(R, X, lam=1.):
    """Conditional logit over each word's candidates: the strongest easy mix of everything except the neighbours."""
    from scipy.optimize import minimize
    I = [(x, r["cands"].index(r["truth"])) for r, x in zip(R, X) if r["truth"] in r["cands"]]; k = X[0].shape[1]
    def f(b):
        L, G = lam * (b @ b) / 2, lam * b
        for x, j in I: s = x @ b; m = s.max(); p = np.exp(s - m); z = p.sum(); L -= s[j] - m - np.log(z); G = G - x[j] + p @ x / z
        return L, G
    return minimize(f, np.full(k, .1), jac=True, method="L-BFGS-B").x


def main(d, signs):
    from guesser.copies import runs
    d = pathlib.Path(d); D = pd.read_pickle(d / "result.pkl"); Z = load(d, "confirm.pkl"); seq, C = Z["seq"], Z["copies"]; R = load(d, "c_main.pkl"); assert [(r["t"], r["i"]) for r in R] == list(zip(D.t, D.i)); two = collections.defaultdict(set)
    for t, s in seq.items():
        for a, b in zip(s, s[1:]):
            if min(a, b) > UNK: two[a, b].add(t)
    fam = np.array([bool(two[seq[x.t][x.i - 1], x.both_w] - C[x.t]) or bool(two[x.both_w, seq[x.t][x.i + 1]] - C[x.t]) for x in D.itertuples()]); s = D.both_p.values >= .9
    for n, m in (("guess seen beside a neighbour elsewhere", fam), ("guess never seen beside either neighbour", ~fam)): x = D[m & s]; print(f"{n}: {int(m.sum())} words, match {D.both[m].mean():.3f} | at 90%+: {len(x)}, match", g(x.both, x.t))
    U = [r for r in load(d, "c_tune.pkl") if not r["stock"]]; XU, XR = [feats(r) for r in U], [feats(r) for r in R]; mu, sd = np.concatenate(XU).mean(0), np.concatenate(XU).std(0) + 1e-9; b = logit(U, [(x - mu) / sd for x in XU]); o = np.array([r["cands"][int(((x - mu) / sd @ b).argmax())] == r["truth"] for r, x in zip(R, XR)], float); print("learned mix of everything but the neighbours:", round(o.mean(), 3), "| neighbours still add", g(D.both - o, D.t), "| 97.5%", say(gain(D.both - o, D.t)))
    E = pickle.load(open(signs, "rb"))[1]; blind = np.array([t not in E or not set(runs(E[t][0], 8)) for t in D.t]); e = D.both - D.none
    for n, m in (("letters the copy check cannot see (no unbroken run of 8 signs)", blind), ("letters it can see", ~blind)): print(f"{n}: {int(m.sum())} words in {D.t[m].nunique()} letters, add", g(e[m], D.t[m]))


if __name__ == "__main__": main(*sys.argv[1:3])
