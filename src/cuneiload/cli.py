"""Command line: cuneiload list | load | glossary | conllu."""
import argparse, sys
from . import core, oracc, schema, text


def main(argv=None):
    ap = argparse.ArgumentParser(prog="cuneiload", description="Load Oracc cuneiform corpora into tables.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", help="list the projects Oracc offers for download")
    for name, hlp in (("load", "load projects and write texts/words/signs as Parquet"),
                      ("conllu", "load projects and write their words as CoNLL-U")):
        p = sub.add_parser(name, help=hlp)
        p.add_argument("projects", nargs="+", help="e.g. rinap/rinap4 saao/saa01")
        p.add_argument("--cache", default=core.DEFAULT_CACHE)
        p.add_argument("--no-download", action="store_true")
        p.add_argument("--out", default="out/tables" if name == "load" else "out/words.conllu")
    g = sub.add_parser("glossary", help="write a project's glossary (headwords and spellings) as CSV")
    g.add_argument("project"); g.add_argument("--cache", default=core.DEFAULT_CACHE)
    g.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    if a.cmd == "list":
        print("\n".join(oracc.list_projects())); return 0
    if a.cmd == "glossary":
        df = oracc.glossary(a.project, a.cache)
        out = a.out or a.project.replace("/", "-") + "-glossary.csv"
        df.to_csv(out, index=False); print(f"{out}: {len(df):,} rows"); return 0
    t = oracc.load(a.projects, a.cache, download_missing=not a.no_download)
    if a.cmd == "load":
        schema.to_parquet(t, a.out)
        for k, df in t.items(): print(f"{k}: {len(df):,} rows")
    else:
        text.to_conllu(t, a.out); print(a.out)
    for p, v in oracc.versions(t).items(): print(f"{p}: Oracc build {v}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
