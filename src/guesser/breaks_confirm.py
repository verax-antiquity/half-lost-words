"""The confirming test on unused half-lost words (records/plan_confirming_test.md).
    PYTHONPATH=src python3 -m guesser.breaks_confirm prep OCR_DIR TABLES OUT | build OUT tune|main|old|one|none|stock | fit OUT | check OUT | test OUT"""
import collections, pathlib, pickle, sys
from multiprocessing import Pool
import numpy as np, pandas as pd
from guesser import breaks
from guesser.breaks_score import BANDS, KEEP, band, context
from guesser.model import KN, UNK, em

GRID = ((.01, .05), (.001, .01), (.001, .001), (1e-4, 1e-4), (1e-5, 1e-5)); HEATS = (.3, .5, .7, .85, 1., 1.2, 1.5); N, FOLDS = 3, 10
load = lambda d, n: pickle.load(open(pathlib.Path(d) / n, "rb"))


def side(x, i, d):
    """Whole words next to place i, up to three, stopping at a break or unread word."""
    n = 0
    while n < N and 0 <= i + d * (n + 1) < len(x) and x[i + d * (n + 1)] > UNK: n += 1
    return n


def prep(S, T, out):
    from guesser.copies import runs
    out = pathlib.Path(out); out.mkdir(exist_ok=True); Z, P, W = load(S, "br/breaks.pkl"), load(S, "bg/prep.pkl"), load(S, "wh/whole.pkl"); L, seq = set(P["letters"]), Z["seq"]; locked = {t for t, p in W["part"].items() if p == "test"}; used = {(r[0], r[1]) for r in Z["test"]}; first = {r[0] for r in Z["test"]}
    w = pd.read_parquet(f"{T}/words.parquet", columns=["text_id", "word_index", "lemma", "pos", "language", "form", "guideword"]); w = w[w.text_id.isin(L) & w.language.fillna("").str.startswith("akk")].sort_values(["text_id", "word_index"], kind="stable"); R, D = collections.defaultdict(list), []
    for t, g in w.groupby("text_id", sort=False):
        x, q = seq[t], Z["signs"][t]; v = [P["words"][l] if isinstance(l, str) else UNK for l in g.lemma]; lost = [sum(b == 2 for _, b in s) for s in q]; o = [a if n == 0 else 0 for a, n in zip(v, lost)]
        for i, (p, f, l) in enumerate(zip(g.pos, g.form, g.lemma)):
            if not 0 < lost[i] < len(q[i]): continue
            a, b = side(x, i, -1), side(x, i, 1); why = "used before" if (t, i) in used else "number" if p == "n" else "no dictionary form" if v[i] <= UNK else "locked letter" if t in locked else ""
            if why: D.append((why, t, i, f, l, p, q[i])); continue
            y = o[:i] + [v[i]] + o[i + 1:]; stock = any(tuple(y[j:j + 6]) in P["stock"] for j in range(max(0, i - 5), i + 1)); r = dict(t=t, i=i, truth=v[i], pat=q[i], l=a, r=b, name=p in breaks.NAMES, form=f, lemma=l, vol=P["vol"].get(t, "?") if "vol" in P else "?"); R["stock" if stock else "none" if a + b == 0 else "one" if min(a, b) == 0 else "old" if t in first else "main"].append(r)
    rng = np.random.default_rng(31); pat = [(r["l"], r["r"]) for r in R["main"]]; R["tune"] = []
    for t, i, v, q, st in Z["tune"]: a, b = pat[rng.integers(len(pat))]; R["tune"].append(dict(t=t, i=i, truth=v, pat=q, l=a, r=b, stock=st, name=Z["lem"][t][i][1] in breaks.NAMES, vol="?"))
    Y = load(S, "gate/fresh/breaks.pkl"); R["clean"] = []
    for t, i, v, q, st in Y["tune"]:
        a, b = pat[rng.integers(len(pat))]
        if not st: R["clean"].append(dict(t=t, i=i, truth=v, pat=q, l=a, r=b, name=False, vol="?"))
    seen = {r["t"] for r in R["clean"]}; [r.update(scored=r["t"] in seen) for r in R["main"]]; lang = w.groupby("text_id").language.agg(lambda x: x.value_counts().index[0]).to_dict()
    E = load(S, "g05/data.pkl")[1]; r8 = {t: set(runs(e, 8)) for t, (e, _) in E.items()}; need = {r["t"] for k in R for r in R[k]}; where = collections.defaultdict(set); cop = {t: {t} for t in need}
    for t in need:
        for x in r8.get(t, ()): where[x].add(t)
    for u, x in r8.items():
        for t, m in collections.Counter(j for y in x for j in where.get(y, ())).items():
            if m >= .2 * len(r8[t]): cop[t].add(u)
    ids = sorted(need); fold = dict(zip(ids, (rng.permutation(len(ids)) % FOLDS).tolist())); pickle.dump(dict(seq=seq, signs=Z["signs"], V=Z["V"], letters=Z["letters"], ruler=Z["ruler"], place=Z["place"], sender=P["sender"], lang=lang, copies=cop, fold=fold, sets=dict(R), dropped=D), open(out / "confirm.pkl", "wb")); print({k: (len(v), len({r["t"] for r in v})) for k, v in R.items()}, "| main letters also in the first test:", len({r["t"] for r in R["main"]} & first), "| locked:", len(need & locked))


def job(a):
    d, f, part = a; Z = load(d, "confirm.pkl"); todo = [r for r in Z["sets"][part] if Z["fold"][r["t"]] == f]; seq, V = Z["seq"], Z["V"]; rev = lambda s: [x[::-1] for x in s]
    if not todo: return []
    W = load(d, "fit.pkl")["ctx"] if part != "tune" else None; out = set().union(*(Z["copies"][t] for t in Z["fold"] if Z["fold"][t] == f)); keep = [t for t in seq if t not in out]; rest = [seq[t] for t in keep]; base = KN(rest, V), KN(rev(rest), V); L = set(Z["letters"]); spell = collections.defaultdict(collections.Counter); freq = collections.Counter(); index = collections.defaultdict(set); cache = {}
    for t in keep:
        for v, q in zip(seq[t], Z["signs"][t]):
            if v > UNK and q: spell[v][tuple(u for u, _ in q)] += 1; freq[v] += 1 if t in L else .1
    for v, c in spell.items():
        for sp in c: [index[u].add(v) for u in sp]
    where = lambda t, i: "open" if i < 12 else "end" if i >= len(seq[t]) - 12 else "middle"; more = {k: collections.defaultdict(collections.Counter) for k in ("sender", "lang", "part")}
    for t in keep:
        if t in L:
            for i, v in enumerate(seq[t]):
                if v > UNK: more["sender"][Z["sender"].get(t) or "?"][v] += 1; more["lang"][Z["lang"].get(t, "?")][v] += 1; more["part"][where(t, i)][v] += 1
    tot = sum(freq.values())
    def share(c, v): n = sum(c.values()); return (c[v] + .5 * freq[v] / tot * 20) / (n + 10)
    def pair(s, o=N + 1): return KN(s, V, o), KN(rev(s), V, o)
    def group(q, t):
        k = q, Z[q].get(t, "?")
        if k not in cache: cache[k] = pair([seq[u] for u in L if u not in out and Z[q].get(u, "?") == k[1]])
        return cache[k]
    def ends(r): x, i = seq[r["t"]], r["i"]; return tuple(x[i - r["l"]:i]), tuple(x[i + 1:i + 1 + r["r"]])
    def rows(M, l, g, vs):
        A = np.zeros((len(vs), len(l) + len(g) + 2, len(M) + 1))
        for a, v in enumerate(vs):
            k = 0
            for j, h, tail in ((0, l, g), (1, g[::-1], l[::-1])):
                for y in (v,) + tail: A[a, k] = [m[j].p(h, y) for m in M] + [min(M[-1][j].seen(h), 2)]; h = (h + (y,))[-N:]; k += 1
        return A
    res = []; E = [ends(r) for r in todo]
    for n, r in enumerate(todo):
        t, i, pat = r["t"], r["i"], r["pat"]; x = seq[t]; M = [base, pair([x[:max(0, i - N)], x[i + 1 + N:]], 2), group("ruler", t), group("place", t)]; l, g = E[n]; live = [u for u, m in pat if m != 2 and u]; pool = set().union(*(index[u] for u in live)) if live else set(spell); memo = {}; S = {}
        def score(v):
            tab = spell[v]; m = max(sum(tab.values()), 1); o = np.zeros(len(GRID) + 1)
            for sp, c in tab.items():
                if sp not in memo:
                    z = []
                    for h, s in ((.01, .2),) + GRID: breaks.HARD = h; z.append(.98 * breaks.fits(sp, pat, s, True) + .02 * breaks.fits(sp, pat, s, False))
                    memo[sp] = np.array(z)
                o += c * memo[sp] / m
            return o
        for v in pool: S[v] = score(v)
        best = sorted(sorted(S), key=lambda v: -freq[v] * S[v][0])[:150]; near = [v for m in M for v in m[0].tops(l, 25) + m[1].tops(g[::-1], 25)]; cand = [v for v in dict.fromkeys(best + near) if v > UNK]; A = rows(M, l, g, cand); o = {**r, "cands": cand, "fits": np.log(np.array([(S[v] if v in S else score(v))[1:] for v in cand]).T + 1e-9), "uni": np.array([[m[0].p((), v) for m in M] for v in cand])}; own = pair([x[:i], x[i + 1:]], 2)[0]; o["bag"] = np.array([own.p((), v) for v in cand]); cs = more["sender"][Z["sender"].get(t) or "?"], more["lang"][Z["lang"].get(t, "?")], more["part"][where(t, i)]; o["more"] = np.array([[share(c, v) for c in cs] for v in cand])
        if part in ("tune", "main"): o["raw"] = A.astype(np.float32)
        if part != "tune":
            o["ctx"] = context(A, W); q = np.random.default_rng(i + 7 * n); ok = [k for k, y in enumerate(todo) if y["t"] != t and Z["ruler"].get(y["t"], "?") == Z["ruler"].get(t, "?")] or [k for k, y in enumerate(todo) if y["t"] != t]; o["swaps"] = np.array([context(rows(M, *E[k], cand), W) for k in q.choice(ok, 4)]); spots = [j for j in range(len(x)) if abs(j - i) > 2 * N and side(x, j, -1) >= r["l"] and side(x, j, 1) >= r["r"]]; o["near"] = np.array([context(rows(M, tuple(x[j - r["l"]:j]), tuple(x[j + 1:j + 1 + r["r"]]), cand), W) for j in q.permutation(spots)[:4]]) if spots else None
        res.append(o)
    return res


def build(d, part):
    f = pathlib.Path(d) / f"c_{part}.pkl"
    if f.exists(): sys.exit(f"{part} is built already.")
    with Pool(3) as p: R = [x for y in p.imap_unordered(job, [(d, k, part) for k in range(FOLDS)]) for x in y]
    pickle.dump(R, open(f, "wb")); print(part, len(R), "built")


def wide(r, how): return np.column_stack([r["uni"], r["more"]]) if how == "more" else np.column_stack([r["uni"][:, 0], r["bag"], r["uni"][:, 2:]])


def points(r, how, F, x=None): k, b = F[how]; return r["fits"][k] + b * (np.log(r["uni"] @ F["uni"]) if how == "none" else np.log(wide(r, how) @ F["w_" + how]) if how in ("more", "bag") else r["ctx"] if x is None else x)


def soft(s): s = np.exp(s - s.max()); return s / s.sum()


def fit(d):
    if (pathlib.Path(d) / "fit.pkl").exists(): sys.exit("Settings are frozen already.")
    U = [r for r in load(d, "c_tune.pkl") if not r["stock"]]; I = [r for r in U if r["truth"] in r["cands"]]; at = lambda r: r["cands"].index(r["truth"]); A = np.concatenate([r["raw"][at(r)] for r in I]); F = {"ctx": em(A[:, :-1], A[:, -1].astype(int)), "uni": em(np.array([r["uni"][at(r)] for r in I]), np.zeros(len(I), int))[0]} | {"w_" + h: em(np.array([wide(r, h)[at(r)] for r in I]), np.zeros(len(I), int))[0] for h in ("more", "bag")}
    for r in U: r["ctx"] = context(r["raw"], F["ctx"])
    for how in ("none", "both", "more", "bag"):
        def worth(g):
            Q = [points(r, how, {**F, how: g}) for r in U]; return np.mean([r["cands"][int(q.argmax())] == r["truth"] for r, q in zip(U, Q)]), sum(np.log(soft(q)[at(r)] + 1e-12) for r, q in zip(U, Q) if r["truth"] in r["cands"])
        T = {(k, b): worth((k, b)) for k in range(len(GRID)) for b in HEATS}; F[how] = max(T, key=T.get); print(how, "penalties", GRID[F[how][0]], "weight", F[how][1], "first guesses", round(T[F[how]][0], 3)); Q = [soft(points(r, how, F)) for r in U]; B = np.array([band(q.max()) for q in Q]); p = np.array([q[at(r)] if r["truth"] in r["cands"] else 0 for q, r in zip(Q, U)]); F[how + "_miss"] = [max((np.log2((1 - e) * p[B == k] + e / 6000).sum(), e) for e in KEEP)[1] if (B == k).any() else .3 for k in range(len(BANDS) + 1)]
    pickle.dump(F, open(pathlib.Path(d) / "fit.pkl", "wb")); print("words", len(U), "| weights", F["uni"].round(2), F["ctx"].round(2).tolist(), "| miss", F["none_miss"], F["both_miss"])


def table(d, part):
    F = load(d, "fit.pkl"); T = []
    for r in load(d, f"c_{part}.pkl"):
        o = {k: r[k] for k in ("t", "i", "truth", "l", "r", "name", "vol")} | dict(part=part, listed=r["truth"] in r["cands"], damaged=any(m == 1 for _, m in r["pat"]), pat=r["pat"])
        for how in ("none", "both", "more", "bag"): q = soft(points(r, how, F)); j = int(q.argmax()); o |= {how: float(r["cands"][j] == r["truth"]), how + "_w": r["cands"][j], how + "_p": q[j] * (1 - F[how + "_miss"][band(q[j])])}
        o["dull"] = [float(r["cands"][int(points(r, "both", F, x).argmax())] == r["truth"]) for x in r["swaps"]]; o["near"] = np.nan if r["near"] is None else np.mean([r["cands"][int(points(r, "both", F, x).argmax())] == r["truth"] for x in r["near"]]); o["scored"] = r.get("scored", False); T.append(o)
    return pd.DataFrame(T)


def gain(v, t, q=97.5, n=5000):
    g = pd.Series(np.asarray(v, float)).groupby(np.asarray(t)).agg(["sum", "size"]).values; i = np.random.default_rng(0).integers(0, len(g), (n, len(g))); m = g[i, 0].sum(1) / g[i, 1].sum(1); return 100 * g[:, 0].sum() / g[:, 1].sum(), *(100 * np.percentile(m, (50 - q / 2, 50 + q / 2)))


def say(x): return "%.1f (%.1f to %.1f)" % x


def check(d):
    """Dull world and known truth. Prints nothing about the real gain."""
    D = table(d, "main"); X, g, ok, G = np.array(D.dull.tolist()), np.random.default_rng(3), 0, []
    for _ in range(200): y = gain(X[np.arange(len(D)), g.integers(0, 4, len(D))] - D.none, D.t, n=300); G.append(y[0]); ok += y[0] >= 3 and y[1] > 0
    print(f"dull world: passes {ok / 200:.3f} of 200, (limit 0.05)"); K = table(d, "stock"); print("known truth, stock phrases:", len(K), "words | no neighbours", round(K.none.mean(), 3), "both", round(K.both.mean(), 3), "| gain, 95%", say(gain(K.both - K.none, K.t, 95)))


def test(d):
    f = pathlib.Path(d) / "result.pkl"
    if f.exists(): sys.exit("The test has been scored once already.")
    D = table(d, "main"); D.to_pickle(f); y = gain(D.both - D.none, D.t); s = D[D.both_p >= .9]; print(len(D), "words,", D.t.nunique(), "letters | no neighbours", say(gain(D.none, D.t, 95)), "| both", say(gain(D.both, D.t, 95)), "\nTEST 1: neighbours add", say(y), "PASS" if y[0] >= 3 and y[1] > 0 else "REAL BUT SMALL" if y[1] > 0 else "NOT CONFIRMED"); print("TEST 2: 90% or more:", len(s), "words, match", say(gain(s.both, s.t, 95)), "PASS" if len(s) >= 100 and s.both.mean() >= .9 else "FAIL")


if __name__ == "__main__": {"prep": prep, "build": build, "fit": fit, "check": check, "test": test}[sys.argv[1]](*sys.argv[2:])
