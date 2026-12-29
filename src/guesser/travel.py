"""The frozen half-lost word guesser on other kinds of text (records/plan_other_texts.md).
    PYTHONPATH=src python3 -m guesser.travel prep TABLES OLD_PREP.pkl SIGNS.pkl FIT.pkl DIR [CHECK_BREAKS.pkl]
    PYTHONPATH=src python3 -m guesser.travel look|score DIR"""
import collections, pathlib, pickle, shutil, sys
from multiprocessing import Pool
import numpy as np, pandas as pd
from guesser.breaks import FOLDS, NEAR, job
from guesser.model import BREAK, UNK

GROUPS = {"assyrian_royal": ("Neo-Assyrian", "Royal Inscription"), "hellenistic_legal": ("Hellenistic", "Legal"), "midbab_letters": ("Middle Babylonian", "letter"), "assyrian_legal": ("Neo-Assyrian", "Legal Transaction"), "babylonian_royal": ("Neo-Babylonian", "Royal Inscription")}


def prep(T, old, signs, fit, d, check=None):
    from guesser.copies import runs
    d = pathlib.Path(d); P = pickle.load(open(old, "rb")); words = P["words"]; t = pd.read_parquet(f"{T}/texts.parquet").drop_duplicates("text_id").set_index("text_id"); good = t.has_edition.fillna(False).astype(bool) & t.superseded_by.isna(); w = pd.read_parquet(f"{T}/words.parquet", columns=["text_id", "word_index", "lemma", "pos", "language", "form", "guideword"]); w = w[w.language.fillna("").str.startswith("akk")].sort_values(["text_id", "word_index"], kind="stable")
    s = pd.read_parquet(f"{T}/signs.parquet", columns=["text_id", "word_index", "sign_index", "utf8", "damage"]).sort_values(["text_id", "word_index", "sign_index"], kind="stable"); code = {"missing": 2, "damaged": 1}; G = collections.defaultdict(list)
    for a, i, u, m in zip(s.text_id, s.word_index, s.utf8.fillna(""), s.damage): G[a, i].append((u, code.get(m, 0)))
    seq, sg, lem = (collections.defaultdict(list) for _ in range(3))
    for a, i, l, p, f, g in zip(w.text_id, w.word_index, w.lemma, w.pos, w.form, w.guideword):
        q = tuple(G.get((a, i), ())); n = sum(m == 2 for _, m in q); v = words[l] if isinstance(l, str) else UNK; seq[a].append(BREAK if n else v); sg[a].append(q); lem[a].append((v, p, f, g, n))
    E = pickle.load(open(signs, "rb"))[1]; r8 = {a: set(runs(e, 8)) for a, (e, _) in E.items()}; print("texts without sign runs for the copy check:", sum(a not in r8 for a in seq), "of", len(seq))
    def hits(ids):
        out = []
        for a in ids:
            x, y = seq[a], lem[a]
            for i in range(NEAR, len(x) - NEAR):
                if min(x[i - NEAR:i] + x[i + 1:i + 1 + NEAR]) <= UNK or y[i][0] <= UNK or y[i][1] == "n" or not sg[a][i] or not 0 < y[i][4] < len(sg[a][i]): continue
                o = [v if n == 0 or j == i else BREAK for j, (v, _, _, _, n) in enumerate(y)]; out.append((a, i, y[i][0], sg[a][i], any(tuple(o[b:b + 6]) in P["stock"] for b in range(max(0, i - 5), i + 1))))
        return out
    if check: Z = pickle.load(open(check, "rb")); print("same half-lost words as the letters study:", sorted(hits(Z["letters"])) == sorted(Z["test"]))
    old_letters = set(P["letters"]); rng = np.random.default_rng(31)
    for g, (per, gen) in GROUPS.items():
        ids = sorted(a for a in t.index[good & (t.period == per) & (t.genre == gen)] if a in seq and a not in old_letters); H = hits(ids); need = sorted({r[0] for r in H}); where = collections.defaultdict(set); cop = {a: {a} for a in need}
        for a in need:
            for x in r8.get(a, ()): where[x].add(a)
        for u, x in r8.items():
            for a, m in collections.Counter(j for y in x for j in where.get(y, ())).items():
                if m >= .2 * len(r8[a]): cop[a].add(u)
        o = d / g; o.mkdir(parents=True, exist_ok=True); shutil.copy(fit, o / "fit.pkl"); pickle.dump(dict(seq=dict(seq), signs=dict(sg), lem={a: lem[a] for a in need}, V=P["V"], letters=ids, ruler=t.ruler.reindex(ids).fillna("?").to_dict(), place=t.provenience.reindex(ids).fillna("?").to_dict(), copies=cop, fold=dict(zip(need, rng.permutation(len(need)) % FOLDS)), test=H, tune=[]), open(o / "breaks.pkl", "wb"))
        print(f"{g:18s} texts {len(ids)}, words tested {len(H)} in {len(need)}, outside stock phrases {sum(not r[4] for r in H)}, copies per text {np.mean([len(c) - 1 for c in cop.values()]):.1f}, kings {t.ruler.reindex(ids).nunique()}, places {t.provenience.reindex(ids).nunique()}")


def look(d):
    d = pathlib.Path(d)
    for g in GROUPS:
        o = d / g / "breaks_test.pkl"
        if o.exists(): continue
        with Pool(3) as p: R = [x for y in p.imap_unordered(job, [(d / g, f, "test") for f in range(FOLDS)]) for x in y]
        pickle.dump(R, open(o, "wb")); print(g, len(R), flush=True)


def score(d):
    from guesser.breaks_score import BINS, main as one
    import contextlib, io
    d = pathlib.Path(d)
    if (d / "all.csv").exists(): sys.exit("Scored once already.")
    F, ok1, bad2, tested = [], 0, 0, 0
    for g in GROUPS:
        with contextlib.redirect_stdout(io.StringIO()): one("test", d / g)
        D = pd.read_pickle(d / g / "table_test.pkl"); D["group"] = g; F.append(D); X = D[~D.stock]; q = (X.both.astype(float) - X.signs).groupby(X.t).agg(["sum", "size"]).values; i = np.random.default_rng(0).integers(0, len(q), (10000, len(q))); m = q[i, 0].sum(1) / q[i, 1].sum(1); lo, hi = np.percentile(m, (.5, 99.5)); gain = q[:, 0].sum() / q[:, 1].sum(); s = X[X.both_p >= .9]
        big = len(X) >= 150; a = gain >= .05 and lo > 0; b = None if len(s) < 50 else s.both.mean() >= .9; tested += big; ok1 += big and a; bad2 += big and b is False
        print(f"\n== {g}: {len(X)} words, {X.t.nunique()} texts ({len(D) - len(X)} more in stock phrases)\n  first guess", {h: round(X[h].mean(), 3) for h in ("signs", "context", "both", "wrong", "nocount")}, "\n  first three", {h: round(X[h + "3"].mean(), 3) for h in ("signs", "context", "both", "wrong")}, f"\n  1. context adds {gain:.3f} (99% range {lo:.3f} to {hi:.3f})", ("PASS" if a else "FAIL") if big else "described only", f"\n  2. sure on {len(s)}, agree {s.both.mean():.3f}", "not enough to say" if b is None else "PASS" if b else "FAIL")
        print("  bands", {str(k): (int(v["size"]), round(v["mean"], 2)) for k, v in X.groupby(pd.cut(X.both_p, (0, .2) + BINS + (1,)), observed=True).both.agg(["size", "mean"]).iterrows()}); print("  names", int(X.name.sum()), X[X.name][["signs", "both"]].mean().round(2).to_dict(), "| stock", D[D.stock][["signs", "both"]].mean().round(2).to_dict())
    pd.concat(F).drop(columns=[c for c in F[0] if c.endswith("_top")]).to_csv(d / "all.csv", index=False); print("\nIT TRAVELS" if ok1 >= 3 and bad2 == 0 else "\nNOT SHOWN TO TRAVEL", f"- context passes in {ok1} of {tested} tested groups; honesty fails in {bad2}")


if __name__ == "__main__": {"prep": prep, "look": look, "score": score}[sys.argv[1]](*sys.argv[2:])
