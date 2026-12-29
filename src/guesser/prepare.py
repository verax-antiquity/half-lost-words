"""From Oracc's files to the word lists every study starts from.
    PYTHONPATH=src python3 -m guesser.prepare tables PROJECTS.txt CACHE TABLES | signs TABLES LABELS.json OUT.pkl | words TABLES DIR | split DRAWS.json DIR
draw_split shows how the letters were split; it is not run."""
import collections, json, pathlib, pickle, sys
import numpy as np, pandas as pd
from guesser.model import BREAK, UNK

SIZES, EDGE, FOLDS = (1, 3, 6), 6, 10


def tables(projects, cache, T):
    from cuneiload import oracc, schema
    names = [x.strip() for x in open(projects) if x.strip()]; schema.to_parquet(oracc.load(names, cache=cache), T)


def signs(T, labels, out):
    from guesser.copies import editions
    lab = json.load(open(labels)); vocab = {a: i + 3 for i, a in enumerate(sorted(set(lab.values())))}; pathlib.Path(out).parent.mkdir(parents=True, exist_ok=True); pickle.dump((vocab, editions(T, lab, vocab)), open(out, "wb"))


def words(T, d):
    """Every text as a list of dictionary words, the letters, their kings and places, stock phrases."""
    d = pathlib.Path(d)
    t = pd.read_parquet(f"{T}/texts.parquet").drop_duplicates("text_id").set_index("text_id"); w = pd.read_parquet(f"{T}/words.parquet", columns=["text_id", "word_index", "lemma", "pos", "damage", "language"]); w = w[w.language.fillna("").str.startswith("akk")].sort_values(["text_id", "word_index"], kind="stable")
    words = {x: i + 2 for i, x in enumerate(sorted(w.lemma.dropna().unique()))}; w["i"] = w.lemma.map(words).fillna(UNK).astype(int); w.loc[w.damage == "missing", "i"] = BREAK
    seq = {k: g.tolist() for k, g in w.groupby("text_id").i}; ok = {k: ((g.damage == "none") & g.lemma.notna()).tolist() for k, g in w.groupby("text_id")}; pos = {k: g.fillna("").tolist() for k, g in w.groupby("text_id").pos}
    L = t[t.project.str.startswith("saao/") & t.genre.fillna("").str.contains("Letter") & t.has_edition.fillna(False).astype(bool) & t.superseded_by.isna() & t.index.isin(list(seq))]; s = L.sender.where(~L.sender.fillna("").str.contains(r"unknown|no sender|^\[|\.\.\.")); n = s.value_counts(); s = s[s.map(n) >= 5]
    rng = np.random.default_rng(0); who = np.array(sorted(s.unique())); who = rng.permutation(who); tune = set(who[:round(.4 * len(who))]); gaps = []
    for k in s.index:
        q = ok[k]
        for z in SIZES:
            c = [i for i in range(EDGE, len(q) - z - EDGE + 1) if all(q[i - EDGE:i + z + EDGE])]
            if c: gaps.append((k, z, int(rng.choice(c))))
    signs = pickle.load(open(d / "../g05/data.pkl", "rb"))[1]; r8 = {}      # sign runs, for finding copies
    from guesser.copies import runs
    for k, (e, _) in signs.items(): r8[k] = set(runs(e, 8))
    tested = {k for k, _, _ in gaps}; where = collections.defaultdict(set)
    for k in tested:
        for x in r8.get(k, ()): where[x].add(k)
    cop = {k: {k} for k in tested}
    for u, x in r8.items():
        for k, m in collections.Counter(j for y in x for j in where.get(y, ())).items():
            if m >= .2 * len(r8[k]): cop[k].add(u)
    c6 = collections.defaultdict(set)
    for k, x in seq.items():
        for i in range(len(x) - 5):
            if min(x[i:i + 6]) > UNK: c6[tuple(x[i:i + 6])].add(k)
    stock = {k for k, v in c6.items() if len(v) >= 10}; test = sorted(tested); fold = dict(zip(test, rng.permutation(len(test)) % FOLDS))
    pickle.dump(dict(seq=seq, pos=pos, V=len(words) + 2, words=words, letters=list(L.index), sender=s.to_dict(), ruler=L.ruler.fillna("?").to_dict(), place=L.provenience.fillna("?").to_dict(), vol=L.project.to_dict(), tune=tune, gaps=gaps, copies=cop, stock=stock, fold=fold), open(d / "prep.pkl", "wb"))
    g = pd.DataFrame(gaps, columns="t k i".split()); g["part"] = g.t.map(s).isin(tune).map({True: "tune", False: "test"}); print(g.groupby(["part", "k"]).agg(letters=("t", "nunique"), senders=("t", lambda x: x.map(s).nunique()))); print("letters", len(L), "vocabulary", len(words), "copies per letter", np.mean([len(v) - 1 for v in cop.values()]))


def split(draws, out):
    """The recorded split. Always this one: a new draw would open letters that are locked for another study."""
    part = json.load(open(draws))["split"]; pickle.dump(dict(part=part), open(pathlib.Path(out) / "whole.pkl", "wb")); print("tuning letters", sum(v == "tune" for v in part.values()), "| locked letters", sum(v == "test" for v in part.values()))


def draw_split(T, old, signs, out):
    """Which letters may be used for tuning, and which stay locked for another study (drawn by families of copies)."""
    out = pathlib.Path(out); P = pickle.load(open(old, "rb")); used = {t for t, _, _ in P["gaps"]}; from guesser.copies import runs
    w = pd.read_parquet(f"{T}/words.parquet", columns=["text_id", "word_index", "lemma", "damage", "language"]); w = w[w.language.fillna("").str.startswith("akk")].sort_values(["text_id", "word_index"], kind="stable")
    lost = (w.damage == "missing").values; fine = ((w.damage == "none") & w.lemma.notna()).values; D = {}
    ids = w.text_id.values; cut = np.flatnonzero(np.r_[True, ids[1:] != ids[:-1], True])
    for a, b in zip(cut[:-1], cut[1:]):
        ok = []; broken = False
        for j in range(a, b):
            if lost[j]:                                        # a run of lost words is one break
                if not broken: ok.append(False)
                broken = True
            else: ok.append(bool(fine[j])); broken = False
        D[ids[a]] = np.array(ok)
    E = pickle.load(open(signs, "rb"))[1]; r8 = {t: set(runs(e, 8)) for t, (e, _) in E.items()}; new = [t for t in P["letters"] if t not in used and t in D]; rng = np.random.default_rng(11); gaps = []
    for t in new:
        k = D[t]
        for z in SIZES:
            c = [i for i in range(EDGE, len(k) - z - EDGE + 1) if k[i - EDGE:i + z + EDGE].all()]
            if c: gaps.append((t, z, int(rng.choice(c))))
    held = sorted({t for t, _, _ in gaps}); where = collections.defaultdict(set); par = {t: t for t in held}
    for t in held:
        for x in r8.get(t, ()): where[x].add(t)
    drop = set(held)
    def root(t):
        while par[t] != t: t = par[t]
        return t
    for u, x in r8.items():
        near = [t for t, m in collections.Counter(j for y in x for j in where.get(y, ())).items() if m >= .2 * len(r8[t])]
        if near: drop.add(u)
        for t in near[1:]: par[root(t)] = root(near[0])        # letters sharing a copy stay on one side
    fam = sorted({root(t) for t in held}); fam = list(rng.permutation(fam)); size = collections.Counter(root(t) for t in held); tune, m = set(), 0
    for f in fam:
        if m >= .3 * len(held): break
        tune.add(f); m += size[f]
    part = {t: "tune" if root(t) in tune else "test" for t in held}
    pickle.dump(dict(part=part), open(out / "whole.pkl", "wb")); print("tuning letters", sum(v == "tune" for v in part.values()), "| locked letters", sum(v == "test" for v in part.values()))


if __name__ == "__main__": {"tables": tables, "signs": signs, "words": words, "split": split}[sys.argv[1]](*sys.argv[2:])
