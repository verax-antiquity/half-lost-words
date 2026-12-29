"""The paper's main figures from a finished run, checked against results/expected.json.
    PYTHONPATH=src python3 -m guesser.figures WORK [--save]      (--save writes the expected file instead of checking against it)"""
import json, pathlib, pickle, shutil, sys
import numpy as np, pandas as pd
from guesser.breaks_confirm import context, gain, load, table
from guesser.breaks_review import rng_of

r1 = lambda x: [round(float(v), 1) for v in x]
WANT = pathlib.Path(__file__).parents[2] / "results" / "expected.json"


def refit(work):
    """Settings chosen again on the mended tuning words, by the same rule."""
    from guesser.breaks_confirm import fit
    a, b = work / "fix/confirm", work / "fix/refit"; b.mkdir(exist_ok=True)
    if (b / "result.pkl").exists(): return
    [shutil.copy(a / f, b / f) for f in ("c_tune.pkl", "confirm.pkl")]; (b / "fit.pkl").unlink(missing_ok=True); fit(b); F, R = load(b, "fit.pkl"), load(a, "c_main.pkl")
    for r in R: r["ctx"] = context(r["raw"], F["ctx"])
    pickle.dump(R, open(b / "c_main.pkl", "wb")); table(b, "main").to_pickle(b / "result.pkl")


def confirming(D, q=97.5): s = D[D.both_p >= .9]; return dict(words=len(D), letters=int(D.t.nunique()), no_neighbours=round(100 * D.none.mean(), 1), with_neighbours=round(100 * D.both.mean(), 1), gain=r1(gain(D.both - D.none, D.t, q)), sure=len(s), sure_match=round(100 * s.both.mean(), 1))


def collect(work):
    has = lambda f: (work / f).exists(); O = {}
    if has("confirm/result.pkl"):
        A = pd.read_pickle(work / "confirm/result.pkl"); O["confirming test, as scored"] = confirming(A); X = np.array(A.dull.tolist()); g = np.random.default_rng(3); ok = 0
        for _ in range(200): y = gain(X[np.arange(len(A)), g.integers(0, 4, len(A))] - A.none, A.t, n=300); ok += y[0] >= 3 and y[1] > 0
        O["dull world: runs of 200 that pass"] = int(ok); keep = {(r["t"], r["i"]) for r in load(work / "fix/confirm", "confirm.pkl")["sets"]["main"]}; L = A[[k in keep for k in zip(A.t, A.i)]]; O["confirming test, faulty words left out (the paper's headline)"] = confirming(L)
    if has("fix/confirm/result.pkl"):
        D = pd.read_pickle(work / "fix/confirm/result.pkl"); O["confirming test, mended"] = confirming(D); s = D[D.none_p >= .9]; O["without neighbours, 90% or more"] = [len(s), round(100 * s.none.mean(), 1)]; O["chances: words and share matched by band"] = [[int(n), round(100 * float(m))] for n, m in D.both.groupby(pd.cut(D.both_p, (0, .2, .5, .7, .85, .9, .95, 1)), observed=True).agg(["size", "mean"]).values]
        h = np.array([r["cands"][int((r["fits"][0] + .7 * r["ctx"]).argmax())] == r["truth"] for r in load(work / "fix/confirm", "c_main.pkl")], float); O["with the first test's settings, gain (95%)"] = r1(gain(h - D.none.values, D.t, 95))
        for k, lab in (("none", "no whole neighbour"), ("one", "a whole neighbour on one side"), ("clean", "words we damaged")):
            if has(f"fix/confirm/c_{k}.pkl"): O[lab + " (95%)"] = confirming(table(work / "fix/confirm", k), 95)
    if has("fix/refit/result.pkl"): O["confirming test, settings chosen again"] = confirming(pd.read_pickle(work / "fix/refit/result.pkl"))
    for f, lab in (("br/table_test.pkl", "first test, as scored"), ("fix/real/table_test.pkl", "first test, mended")):
        if has(f): T = pd.read_pickle(work / f); T = T[~T.stock]; s = T[T.both_p >= .9]; O[lab] = dict(words=len(T), signs=round(100 * T.signs.mean(), 1), both=round(100 * T.both.mean(), 1), gain=rng_of(T.both.astype(float) - T.signs, T.t, 97.5), sure=len(s), sure_match=round(100 * s.both.mean(), 1))
    if has("fix/tr/all.csv"): T = pd.read_csv(work / "fix/tr/all.csv"); T = T[~T.stock]; O["five other kinds of text, mended: words, signs only, both"] = {g: [len(x), round(100 * x.signs.mean(), 1), round(100 * x.both.mean(), 1)] for g, x in T.groupby("group")}
    return O


def main(work, save=None):
    work = pathlib.Path(work)
    if (work / "fix/confirm/c_tune.pkl").exists(): refit(work)
    O = collect(work)
    if save: WANT.write_text(json.dumps(O, indent=1, ensure_ascii=False) + "\n"); print("saved", len(O), "entries"); return
    W = json.loads(WANT.read_text()); bad = 0
    for k, v in O.items(): same = json.loads(json.dumps(v)) == W.get(k); bad += not same; print("same     " if same else "DIFFERENT", k, v, "" if same else f"\n          expected {W.get(k)}")
    for k in W.keys() - O.keys(): print("not run  ", k)
    print(f"{len(O) - bad} of {len(O)} entries match; {len(W.keys() - O.keys())} not run"); sys.exit(bool(bad or not O))


if __name__ == "__main__": main(*sys.argv[1:3])
