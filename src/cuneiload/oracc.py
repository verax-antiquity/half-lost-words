"""Oracc adapter: project JSON zips -> texts / words / signs.

Zips are read in place (not unzipped). Sub-project zips are needed for per-text
JSON (umbrella zips such as rinap.zip can have an empty corpusjson/).

Sign types come from Oracc's own GDL markup in each word's `gdl` node:
  role=logo or an uppercase `s` value -> logogram; `v` -> syllabic;
  det=semantic -> determinative; det=phonetic -> phonetic complement;
  `n`/`r` -> number; broken `x` and anything else -> unknown.
(Approved by the owner at gate 1, 2026-12-21.)
"""
import json, os, re, zipfile, argparse
import pandas as pd
from . import core, schema

BASE_URL = "https://build-oracc.museum.upenn.edu/json/"
SOURCE = "oracc"
# catalogue field -> texts column
CAT_MAP = {"designation": "designation", "language": "language", "period": "period",
           "genre": "genre", "subgenre": "subgenre", "provenience": "provenience",
           "ruler": "ruler", "date_of_origin": "date_of_origin",
           "ancient_author": "sender", "ancient_recipient": "recipient"}


def zip_name(project):
    return project.replace("/", "-") + ".zip"


def zip_path(project, cache=core.DEFAULT_CACHE):
    return os.path.join(cache, "oracc", zip_name(project))


def download(project, cache=core.DEFAULT_CACHE, **kw):
    return core.fetch(BASE_URL + zip_name(project), zip_path(project, cache), **kw)


# ---------- signs ----------
def _damage(leaf):
    return {"missing": "missing", "damaged": "damaged"}.get(leaf.get("break"), "none")


def _flags(leaf):
    f = ""
    if leaf.get("queried"): f += "?"
    if leaf.get("gdl_collated"): f += "*"
    if leaf.get("gdl_em"): f += "!"
    return f


def _value(leaf):
    for k in ("v", "s", "form", "r"):
        if k in leaf: return leaf[k]
    if leaf.get("x") or "x" in leaf: return "x"
    return leaf.get("p", "")


def _leaf_type(leaf, ctx):
    if ctx: return ctx
    if "n" in leaf or "r" in leaf or "t" in leaf or "sexified" in leaf: return "number"
    if leaf.get("x") or leaf.get("v") == "x": return "unknown"
    if leaf.get("role") == "logo" or "s" in leaf: return "logogram"
    if "v" in leaf: return "syllabic"
    if "form" in leaf: return "logogram" if leaf["form"][:1].isupper() else "syllabic"
    return "unknown"


def parse_gdl(gdl):
    """Flatten a word's gdl list into [(value, sign_type, damage, flags)]."""
    return [x[:4] for x in _parse_gdl_full(gdl)]


def _parse_gdl_full(gdl):
    """As parse_gdl, plus each sign's cuneiform character (utf8) where the project gives it."""
    out = []

    def walk(g, ctx):
        if isinstance(g, list):
            for x in g: walk(x, ctx)
            return
        if not isinstance(g, dict): return
        c = ctx
        if g.get("det") == "semantic": c = "determinative"
        elif g.get("det") == "phonetic": c = "phonetic complement"
        kids = [g[k] for k in ("seq", "group", "gdl") if k in g]
        if kids:
            for k in kids: walk(k, c)
            return
        t = _leaf_type(g, None)
        if c and t not in ("number", "unknown"): t = c   # determinative/complement wins over logo/syll
        elif c == "determinative" and t == "unknown": t = c
        out.append((_value(g), t, _damage(g), _flags(g), g.get("utf8")))

    walk(gdl, None)
    return out


def _word_damage(signs):
    ds = {x[2] for x in signs}
    return "missing" if "missing" in ds else "damaged" if "damaged" in ds else "none"


# ---------- per-text JSON ----------
def parse_text(doc, project):
    """Return (words rows, signs rows) for one corpusjson document."""
    tid = doc.get("textid")
    words, signs = [], []
    state = {"line": None, "pos": 0}

    def word(l):
        f = l.get("f", {})
        ref = l.get("ref")
        # One written word with two lemmas (e.g. {LU2}EN.NAM = bel pihati) comes as
        # consecutive l nodes sharing a ref: keep a words row per lemma, but give the
        # signs only to the first, so the spelling is counted once.
        repeat = bool(ref) and bool(words) and words[-1][4] == ref
        sg = [] if repeat else _parse_gdl_full(f.get("gdl", []))
        if repeat: state["pos"] -= 1
        wi = len(words)
        words.append([SOURCE, project, tid, wi, ref, state["line"], state["pos"],
                      f.get("form"), f.get("cf"), f.get("gw"), f.get("pos"), f.get("sense"),
                      f.get("norm"), f.get("lang"), words[-1][14] if repeat else _word_damage(sg)])
        for si, (v, t, d, fl, u) in enumerate(sg):
            signs.append([SOURCE, project, tid, wi, si, v, t, d, fl, u])
        state["pos"] += 1

    def walk(n):
        if isinstance(n, list):
            for x in n: walk(x)
            return
        if not isinstance(n, dict): return
        node = n.get("node")
        if node == "d" and n.get("type") == "line-start":
            state["line"], state["pos"] = n.get("label"), 0
        elif node == "l":
            word(n); return
        elif node == "ll":                      # ambiguous lemmatisation: keep the first
            ls = [x for x in n.get("choices", n.get("cdl", [])) if isinstance(x, dict) and x.get("node") == "l"]
            if ls: word(ls[0])
            return
        walk(n.get("cdl", []))

    walk(doc.get("cdl", []))
    return words, signs


# ---------- project ----------
def read_project(zpath, project):
    """Read one project zip. Returns dict of DataFrames."""
    with zipfile.ZipFile(zpath) as z:
        names = z.namelist()
        def js(name):
            return json.loads(z.read(name)) if name in names else None
        meta = js(f"{project}/metadata.json") or {}
        cat = (js(f"{project}/catalogue.json") or {}).get("members", {})
        words, signs, edited = [], [], set()
        pat = re.compile(re.escape(project) + r"/corpusjson/([^/]+)\.json$")
        for name in sorted(names):
            m = pat.match(name)
            if not m: continue
            try:
                doc = json.loads(z.read(name))
            except ValueError:
                continue                         # Oracc ships some empty files
            w, s = parse_text(doc, project)
            edited.add(m.group(1)); words += w; signs += s
    snap = meta.get("UTC-timestamp")
    texts = []
    for tid, m in cat.items():
        row = {"source": SOURCE, "project": project, "text_id": tid, "snapshot": snap,
               "has_edition": tid in edited, "superseded_by": None, "raw": json.dumps(m, ensure_ascii=False)}
        for k, col in CAT_MAP.items(): row[col] = m.get(k)
        texts.append(row)
    for tid in edited - set(cat):              # edited but not catalogued: keep, flag via empty metadata
        texts.append({"source": SOURCE, "project": project, "text_id": tid, "snapshot": snap,
                      "has_edition": True, "superseded_by": None, "raw": None})
    return {"texts": pd.DataFrame(texts).reindex(columns=schema.TEXTS),
            "words": pd.DataFrame(words, columns=schema.WORDS),
            "signs": pd.DataFrame(signs, columns=schema.SIGNS)}


_TWICE = re.compile(r"edited twice in the SAA series: SAA (\d+) (\d+) \((\w+)\) and SAA (\d+) (\d+) \((\w+)\)")


def drop_superseded(t):
    """SAAo letters edited in two SAA volumes: keep the later edition (owner decision, gate 1).
    The earlier text keeps its texts row, with superseded_by set, but loses its words and signs
    when the later edition is loaded. Joins ('Join: ...') are different fragments, not duplicates."""
    texts = t["texts"]
    loaded = set(texts.text_id[texts.has_edition])
    sup = {}
    for raw in texts.raw.dropna():
        m = _TWICE.search(raw)
        if not m: continue
        a, b = (int(m[1]), int(m[2]), m[3]), (int(m[4]), int(m[5]), m[6])
        old, new = sorted([a, b])
        if new[2] in loaded: sup[old[2]] = new[2]
    texts["superseded_by"] = texts.text_id.map(sup)
    for k in ("words", "signs"):
        t[k] = t[k][~t[k].text_id.isin(sup)].reset_index(drop=True)
    return t


def drop_shared(t):
    """Some tablets are edited in two projects (e.g. cams/gkab and atae/huzirina). Keep the copy from the
    project listed first and drop the rest, so each tablet is counted once. A copy with no words (a catalogue
    entry only) is kept only if no project has words for that tablet. Prints what it drops."""
    x = t["texts"]
    has = t["words"][["source", "text_id", "project"]].drop_duplicates().assign(_empty=False)
    x = x.merge(has, on=["source", "text_id", "project"], how="left")
    x["_empty"] = x["_empty"].isna()
    x = x.sort_values("_empty", kind="stable").drop(columns="_empty")
    first = x.drop_duplicates(["source", "text_id"])[["source", "text_id", "project"]]
    dup = x[x.duplicated(["source", "text_id"])]
    if len(dup):
        print(f"shared texts: kept 1 copy of {dup.text_id.nunique()} texts edited in more than one project; dropped",
              dup.project.value_counts().to_dict())
        t["texts"] = t["texts"].merge(first, on=["source", "text_id", "project"]).reset_index(drop=True)
        for k in ("words", "signs"):
            m = t[k].merge(first, on=["source", "text_id"], suffixes=("", "_keep"))
            t[k] = m[m.project == m.project_keep].drop(columns="project_keep").reset_index(drop=True)
    return t


def list_projects(url=BASE_URL):
    """Names of the projects Oracc offers for download, e.g. ['adsd', 'saao/saa01', ...], read from the
    server's file listing. Umbrella projects are listed too; load their sub-projects for texts."""
    html = core.get_text(url)
    return sorted({m.replace("-", "/") for m in re.findall(r'href="([^"/]+)\.zip"', html)})


def versions(tables):
    """Oracc's build timestamp for each loaded project, to cite with results: {project: timestamp}."""
    t = tables["texts"]
    return t.dropna(subset=["snapshot"]).groupby("project").snapshot.first().to_dict()


def glossary(project, cache=core.DEFAULT_CACHE, download_missing=True):
    """A project's dictionaries (gloss-*.json): one row per spelling of each headword.
    Columns: project, lang, cf (dictionary form), gw (guideword), pos, headword_count, form, form_count."""
    zp = zip_path(project, cache)
    if not os.path.exists(zp):
        if not download_missing: raise FileNotFoundError(zp)
        download(project, cache)
    rows = []
    with zipfile.ZipFile(zp) as z:
        for name in z.namelist():
            if not re.fullmatch(re.escape(project) + r"/gloss-[^/]+\.json", name): continue
            g = json.loads(z.read(name))
            for e in g.get("entries", []):
                forms = e.get("forms") or [{}]
                for f in forms:
                    rows.append([project, g.get("lang"), e.get("cf"), e.get("gw"), e.get("pos"),
                                 int(e.get("icount", 0) or 0), f.get("n"), int(f.get("icount", 0) or 0)])
    return pd.DataFrame(rows, columns=["project", "lang", "cf", "gw", "pos", "headword_count", "form", "form_count"])


def cached_projects(cache=core.DEFAULT_CACHE):
    """Projects whose zips are already in the cache, e.g. ['rinap/rinap1', 'saao/saa01', 'riao']."""
    d = os.path.join(cache, "oracc")
    if not os.path.isdir(d): return []
    return sorted(f[:-4].replace("-", "/", 1) for f in os.listdir(d) if f.endswith(".zip"))


def load_cached(cache=core.DEFAULT_CACHE, prefer=("rinap/", "saao/"), **kw):
    """Load every cached project. Projects starting with a `prefer` prefix come first, so when a tablet is
    edited in two projects (e.g. RINAP and RIAo) their copy is kept."""
    ps = cached_projects(cache)
    first = [p for p in ps if p.startswith(tuple(prefer))]
    return load(first + [p for p in ps if p not in first], cache=cache, download_missing=False, **kw)


def load(projects, cache=core.DEFAULT_CACHE, download_missing=True, validate=True, keep_superseded=False,
         keep_shared=False):
    """Load several Oracc projects (e.g. 'rinap/rinap4', 'saao/saa01') into one set of tables.
    A tablet edited in more than one project is kept once (the first project listed that has words for it wins) unless keep_shared=True."""
    parts = []
    for p in projects:
        zp = zip_path(p, cache)
        if not os.path.exists(zp):
            if not download_missing: raise FileNotFoundError(zp)
            download(p, cache)
        parts.append(read_project(zp, p))
    t = {k: pd.concat([x[k] for x in parts], ignore_index=True) if parts else schema.empty(k)
         for k in ("texts", "words", "signs")}
    if not keep_superseded: t = drop_superseded(t)
    if not keep_shared: t = drop_shared(t)
    t["words"]["word_index"] = t["words"]["word_index"].astype("int64")
    for k in ("word_index", "sign_index"): t["signs"][k] = t["signs"][k].astype("int64")
    return schema.validate(t) if validate else t


def main(argv=None):
    from .cli import main as cli_main
    return cli_main(["load"] + list(argv if argv is not None else __import__("sys").argv[1:]))


if __name__ == "__main__":
    main()
