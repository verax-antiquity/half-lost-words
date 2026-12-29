"""The simple guesser on real half-lost words (records/plan_first_test.md).
    PYTHONPATH=src python3 -m guesser.breaks prep TABLES OLD_PREP.pkl WHOLE.pkl SIGNS.pkl DIR DRAWS.json|new
    PYTHONPATH=src python3 -m guesser.breaks look DIR tune|test"""
import collections, pathlib, pickle, sys
from multiprocessing import Pool
import numpy as np
from guesser.model import BACK, BREAK, KN, UNK

NEAR, FOLDS, HARD = 3, 10, .01           # whole words each side; model rebuilds; what a clear sign that disagrees does to a word
SOFT = (.05, .2, .5)                     # the same for a damaged sign: choices for tuning
NAMES = ("PN", "GN", "DN", "SN", "EN", "RN", "TN", "WN")


def prep(T, old, whole, signs, d, draws, name="tuning", clean_words=900):
    """draws: the recorded draws (data/draws.json), or "new" to draw afresh."""
    import json, pandas as pd
    from guesser.copies import runs
    X = None if draws == "new" else json.load(open(draws))[name]
    P, W = pickle.load(open(old, "rb")), pickle.load(open(whole, "rb")); words, letters = P["words"], set(P["letters"]); w = pd.read_parquet(f"{T}/words.parquet", columns=["text_id", "word_index", "lemma", "pos", "language", "form", "guideword"]); w = w[w.language.fillna("").str.startswith("akk")].sort_values(["text_id", "word_index"], kind="stable")
    s = pd.read_parquet(f"{T}/signs.parquet", columns=["text_id", "word_index", "sign_index", "utf8", "damage"]).sort_values(["text_id", "word_index", "sign_index"], kind="stable"); code = {"missing": 2, "damaged": 1}; G = collections.defaultdict(list)
    for t, i, u, m in zip(s.text_id, s.word_index, s.utf8.fillna(""), s.damage): G[t, i].append((u, code.get(m, 0)))
    seq, sg, lem = collections.defaultdict(list), collections.defaultdict(list), collections.defaultdict(list)
    for t, i, l, p, f, g in zip(w.text_id, w.word_index, w.lemma, w.pos, w.form, w.guideword):
        q = tuple(G.get((t, i), ())); n = sum(m == 2 for _, m in q); v = words[l] if isinstance(l, str) else UNK; seq[t].append(BREAK if n else v); sg[t].append(q); lem[t].append((v, p, f, g, n))
    hit, clean = [], []
    for t in letters:
        x, y = seq[t], lem[t]
        for i in range(NEAR, len(x) - NEAR):
            if min(x[i - NEAR:i] + x[i + 1:i + 1 + NEAR]) <= UNK or y[i][0] <= UNK or y[i][1] == "n" or not sg[t][i]: continue
            n = y[i][4]; o = [v if n == 0 or j == i else BREAK for j, (v, _, _, _, n) in enumerate(y)]; stock = any(tuple(o[a:a + 6]) in P["stock"] for a in range(max(0, i - 5), i + 1)); r = (t, i, y[i][0], sg[t][i], stock)
            if 0 < n < len(sg[t][i]): hit.append(r)
            elif n == 0 and W["part"].get(t) == "tune" and all(m == 0 for _, m in sg[t][i]) and len(sg[t][i]) > 1: clean.append(r)
    if X: place = {t: k for k, t in enumerate(X["order"])}; hit.sort(key=lambda r: (place[r[0]], r[1]))
    rng = np.random.default_rng(21); shape = collections.defaultdict(list)
    for r in hit: shape[len(r[3])].append(tuple(m for _, m in r[3]))
    real = np.array([len(r[3]) for r in hit]); size = collections.Counter(real); have = collections.defaultdict(list)
    for r in sorted(clean): have[len(r[3])].append(r)
    tune = []
    for n in sorted(size):                                        # clean words, damaged in the same shapes and lengths as the real ones
        c = have[n]; k = min(len(c), round(clean_words * size[n] / len(hit)))
        for j in rng.permutation(len(c))[:k]: t, i, v, q, st = c[j]; m = shape[n][rng.integers(len(shape[n]))]; tune.append((t, i, v, tuple((u, b) for (u, _), b in zip(q, m)), st))
    if X: at = {(r[0], r[1]): r for r in clean}; tune = [(t, i, at[t, i][2], tuple((u, int(b)) for (u, _), b in zip(at[t, i][3], m)), at[t, i][4]) for t, i, m in X["words"]]
    E = pickle.load(open(signs, "rb"))[1]; r8 = {t: set(runs(e, 8)) for t, (e, _) in E.items()}; need = {r[0] for r in hit + tune}; where = collections.defaultdict(set); cop = {t: {t} for t in need}
    for t in need:
        for x in r8.get(t, ()): where[x].add(t)
    for u, x in r8.items():
        for t, m in collections.Counter(j for y in x for j in where.get(y, ())).items():
            if m >= .2 * len(r8[t]): cop[t].add(u)
    ids = sorted(need); fold = X["fold"] if X else dict(zip(ids, rng.permutation(len(ids)) % FOLDS)); assert set(fold) == set(ids); pickle.dump(dict(seq=dict(seq), signs=dict(sg), lem={t: lem[t] for t in need}, V=P["V"], letters=sorted(letters), ruler=P["ruler"], place=P["place"], copies=cop, fold=fold, test=hit, tune=tune), open(pathlib.Path(d) / "breaks.pkl", "wb"))
    print("half-lost words", len(hit), "in", len({r[0] for r in hit}), "letters; outside stock phrases", sum(not r[4] for r in hit), "| clean tuning words", len(tune), "in", len({r[0] for r in tune}), "letters")


def fits(sp, pat, soft, count):
    """How well a spelling fits the surviving signs. With count: the same number of signs. Without: any number, at least one, in each lost stretch."""
    def one(u, q): return 1.0 if not q[0] or u == q[0] else (HARD if q[1] == 0 else soft)
    if len(sp) == len(pat): exact = float(np.prod([one(u, q) for u, q in zip(sp, pat) if q[1] != 2]))
    else: exact = 0.0
    if count: return exact
    parts = []
    for q in pat:
        if q[1] != 2: parts.append(q)
        elif not parts or parts[-1] is not None: parts.append(None)
    best = {0: 1.0}
    for k, q in enumerate(parts):
        new = {}
        for a, v in best.items():
            for b in (range(a + 1, len(sp) + 1) if q is None else [a + 1] if a < len(sp) else []): z = v * (1 if q is None else one(sp[a], q)); new[b] = max(new.get(b, 0), z)
        best = new
    return best.get(len(sp), 0.0)


EXTRA = None                             # used by breaks_gates only: frozen weights for scoring swapped contexts


def extra(r, C, todo, rows, cand, Z):
    """Post hoc (breaks_gates): chances without any neighbours, and context scores from other letters under the same king."""
    t = r[0]; n = next(k for k, x in enumerate(todo) if x is r); M = C[n][0]; uni = np.array([[m[0].p((), v) for m in M] for v in cand]); g = np.random.default_rng(r[1] + 7 * n); near = [k for k, x in enumerate(todo) if x[0] != t and Z["ruler"].get(x[0], "?") == Z["ruler"].get(t, "?")] or [k for k, x in enumerate(todo) if x[0] != t]; S = []
    for k in g.choice(near, 4): A = rows((M, C[k][1], C[k][2]), cand); b = A[:, :, -1].astype(int); S.append(np.log((A[:, :, :-1] * EXTRA[b]).sum(-1)).sum(1) / 2)
    return dict(uni=uni, swaps=np.array(S))


def rev(x): return [a[::-1] for a in x]


def job(a):
    d, f, part = a; Z = pickle.load(open(pathlib.Path(d) / "breaks.pkl", "rb")); todo = [r for r in Z[part] if Z["fold"][r[0]] == f]; seq, V = Z["seq"], Z["V"]
    if not todo: return []
    out = set().union(*(Z["copies"][t] for t in Z["fold"] if Z["fold"][t] == f)); keep = [t for t in seq if t not in out]; rest = [seq[t] for t in keep]; base = KN(rest, V), KN(rev(rest), V); L = set(Z["letters"]); spell = collections.defaultdict(collections.Counter); freq = collections.Counter()
    for t in keep:
        for v, q in zip(seq[t], Z["signs"][t]):
            if v > UNK and q: spell[v][tuple(u for u, _ in q)] += 1; freq[v] += 1 if t in L else .1
    index = collections.defaultdict(set); size = collections.defaultdict(set)
    for v, c in spell.items():
        for sp in c: size[len(sp)].add(v); [index[u].add(v) for u in sp]
    cache = {}
    def pair(s, o=BACK + 1): return KN(s, V, o), KN(rev(s), V, o)
    def group(q, t):
        k = q, Z[q].get(t, "?")
        if k not in cache: cache[k] = pair([seq[u] for u in L if u not in out and Z[q].get(u, "?") == k[1]])
        return cache[k]
    def context(r):
        t, i = r[:2]; x = seq[t]; M = [base, pair([x[:max(0, i - BACK)], x[i + 1 + BACK:]], 2), group("ruler", t), group("place", t)]; return M, tuple(x[i - BACK:i]), tuple(x[i + 1:i + 1 + BACK])
    C = [context(r) for r in todo]; res = []; tot = sum(freq.values())
    for n, r in enumerate(todo):
        t, i, truth, pat, stock = r; M, l, g = C[n]; o = next((k for k in range(n + 1, n + len(todo)) if todo[k % len(todo)][0] != t), n) % len(todo); live = [u for u, m in pat if m != 2 and u]
        pool = set().union(*(index[u] for u in live)) if live else set(size[len(pat)]); S = {}
        for v in pool:
            tab = spell[v]; m = sum(tab.values()); S[v] = [sum(c * fits(sp, pat, soft, cnt) for sp, c in tab.items()) / m for cnt in (True, False) for soft in SOFT]
        best = sorted(S, key=lambda v: -freq[v] * (S[v][1] + S[v][4]))[:150]; near = [v for m in M for v in m[0].tops(l, 25) + m[1].tops(g[::-1], 25)]; cand = [v for v in dict.fromkeys(best + near) if v > UNK]
        def rows(c, vs):
            M, l, g = c; A = np.zeros((len(vs), 2 * (BACK + 1), len(M) + 1))
            for a, v in enumerate(vs):
                k = 0
                for j, h, tail in ((0, l, g), (1, g[::-1], l[::-1])):
                    for y in (v,) + tail: A[a, k] = [m[j].p(h, y) for m in M] + [min(M[-1][j].seen(h), 2)]; h = (h + (y,))[-BACK:]; k += 1
            return A
        res.append(dict(t=t, i=i, truth=truth, pat=pat, stock=stock, cands=cand, fit=np.array([S.get(v) or [sum(c * fits(sp, pat, soft, cnt) for sp, c in spell[v].items()) / max(sum(spell[v].values()), 1) for cnt in (True, False) for soft in SOFT] for v in cand]), freq=np.array([freq[v] / tot for v in cand]), ctx=rows(C[n], cand), wrong=rows(C[o], cand), **(extra(r, C, todo, rows, cand, Z) if EXTRA is not None else {}), name=Z["lem"][t][i][1] in NAMES))
    return res


if __name__ == "__main__":
    if sys.argv[1] == "prep": prep(*sys.argv[2:8])
    else:
        d, part = sys.argv[2:4]; o = pathlib.Path(d) / f"breaks_{part}.pkl"
        if part == "test" and o.exists(): sys.exit("The test has been built once already.")
        with Pool(3) as p: R = [x for y in p.imap_unordered(job, [(d, f, part) for f in range(FOLDS)]) for x in y]
        pickle.dump(R, open(o, "wb")); print(part, len(R), "editor's word among the candidates:", round(float(np.mean([r["truth"] in r["cands"] for r in R])), 3))
