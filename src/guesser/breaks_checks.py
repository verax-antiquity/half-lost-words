"""Post hoc checks on the real-breaks result, for the paper.   PYTHONPATH=src python3 -m guesser.breaks_checks DIR TABLES"""
import pathlib, pickle, sys
import numpy as np, pandas as pd


def line(n, X):
    g = (X.both.astype(float) - X.signs).groupby(X.t).agg(["sum", "size"]).values; i = np.random.default_rng(1).integers(0, len(g), (4000, len(g))); m = g[i, 0].sum(1) / g[i, 1].sum(1); s = X[X.both_p >= .9]
    print(f"{n:34s} {len(X):5d} words  signs {X.signs.mean():.3f}  both {X.both.mean():.3f}  gain {X.both.mean() - X.signs.mean():.3f} ({np.percentile(m, 2.5):.3f} to {np.percentile(m, 97.5):.3f})  sure {len(s)}, agree {s.both.mean():.3f}")


def main(d, T):
    d = pathlib.Path(d); D = pd.read_pickle(d / "table_test.pkl"); Z = pickle.load(open(d / "breaks.pkl", "rb")); X = D[~D.stock].copy(); tuned = {r[0] for r in Z["tune"]}; L = [Z["lem"][t][i] for t, i in zip(X.t, X.i)]; X["pos"] = [x[1] for x in L]; X["form"] = [x[2] for x in L]
    t = pd.read_parquet(f"{T}/texts.parquet").drop_duplicates("text_id").set_index("text_id"); w = pd.read_parquet(f"{T}/words.parquet", columns=["text_id", "language"]); w = w[w.text_id.isin(set(X.t)) & w.language.fillna("").str.startswith("akk")]; X["dialect"] = X.t.map(w.groupby("text_id").language.agg(lambda x: x.mode().iloc[0])); X["vol"] = X.t.map(t.project)
    line("all", X); line("letters not used in tuning", X[~X.t.isin(tuned)]); line("letters used in tuning", X[X.t.isin(tuned)]); line("one word per letter (first)", X.groupby("t").head(1))
    for v, q in X.groupby("dialect"): line(str(v), q) if len(q) >= 30 else None
    for v, q in X.groupby("vol"): line(str(v), q) if len(q) >= 60 else None
    for v, q in X.groupby(X.pos.map(lambda p: "nouns" if p == "N" else "verbs" if p in ("V", "V/i", "V/t") else "names" if p in ("PN", "GN", "DN", "SN", "EN", "RN", "TN", "WN") else "small words")): line(v, q)
    line("a damaged sign among survivors", X[[any(m == 1 for _, m in Z["signs"][t][i]) for t, i in zip(X.t, X.i)]]); line("all survivors clear", X[[all(m != 1 for _, m in Z["signs"][t][i]) for t, i in zip(X.t, X.i)]])
    for q in (.5, .7, .8, .9, .95): s, u = X[X.both_p >= q], X[X.signs_p >= q]; print(f"sure at {q}: both {len(s)} words, {s.both.mean():.3f} | signs only {len(u)}, {u.signs.mean():.3f}")
    print("changed first guess:", int((X.both & ~X.signs).sum()), "mended,", int((X.signs & ~X.both).sum()), "spoiled")


if __name__ == "__main__": main(*sys.argv[1:3])
