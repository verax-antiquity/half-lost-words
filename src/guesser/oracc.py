"""Read Oracc's project files into the three tables this study uses: texts, words, signs.

One row per dictionary word (a written word with two lemmas gives two rows with one word_ref; its signs go with the first).
A tablet edited in two projects is kept once, from the project listed first that has words for it.
A letter edited in two SAA volumes keeps only the later edition's words."""
import http.client, json, os, re, shutil, ssl, time, urllib.parse, urllib.request, zipfile
import pandas as pd

URL = "https://build-oracc.museum.upenn.edu/json/"
CATALOGUE = {"designation": "designation", "language": "language", "period": "period", "genre": "genre", "subgenre": "subgenre", "provenience": "provenience", "ruler": "ruler", "date_of_origin": "date_of_origin", "sender": "ancient_author", "recipient": "ancient_recipient"}
KEY = ["source", "project", "text_id"]
COLUMNS = {"texts": KEY + list(CATALOGUE) + ["snapshot", "has_edition", "superseded_by", "raw"],
           "words": KEY + ["word_index", "word_ref", "line_ref", "position", "form", "lemma", "guideword", "pos", "sense", "norm", "language", "damage"],
           "signs": KEY + ["word_index", "sign_index", "sign_value", "sign_type", "damage", "flags", "utf8"]}


# ---------- download ----------
def _trust(host):
    """Oracc's server leaves out its intermediate certificate. Fetch it from the address the certificate gives;
    checking stays on, since it must itself lead to a trusted root."""
    from cryptography import x509
    from cryptography.hazmat.primitives.serialization import Encoding
    raw = ssl.create_default_context(); raw.check_hostname = False; raw.verify_mode = ssl.CERT_NONE
    proxy = None if urllib.request.proxy_bypass(host) else urllib.parse.urlsplit(urllib.request.getproxies().get("https", "")).netloc.split("@")[-1]
    c = http.client.HTTPSConnection(proxy or host, timeout=30, context=raw)
    if proxy: c.set_tunnel(host, 443)
    c.connect(); leaf = x509.load_der_x509_certificate(c.sock.getpeercert(binary_form=True)); c.close()
    good = ssl.create_default_context()
    try: import certifi; good.load_verify_locations(certifi.where())
    except ImportError: pass
    for d in leaf.extensions.get_extension_for_class(x509.AuthorityInformationAccess).value:
        if d.access_method == x509.oid.AuthorityInformationAccessOID.CA_ISSUERS:
            b = urllib.request.urlopen(d.access_location.value, timeout=30).read()
            try: c = x509.load_der_x509_certificate(b)
            except ValueError: c = x509.load_pem_x509_certificate(b)
            good.load_verify_locations(cadata=c.public_bytes(Encoding.PEM).decode())
    return good


def fetch(project, cache):
    """The project's zip, downloaded if it is not there yet."""
    name = project.replace("/", "-") + ".zip"; path = os.path.join(cache, "oracc", name); ctx = last = None
    if os.path.exists(path): return path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for i in range(4):
        try:
            with urllib.request.urlopen(URL + name, timeout=120, context=ctx) as r, open(path + ".part", "wb") as f: shutil.copyfileobj(r, f)
            os.replace(path + ".part", path); return path
        except Exception as e:
            last = e
            if "CERTIFICATE_VERIFY_FAILED" in str(e) and ctx is None: ctx = _trust(urllib.parse.urlsplit(URL).hostname)
            else: time.sleep(5 * (i + 1))
    raise RuntimeError(f"could not download {name}: {last}")


# ---------- one text ----------
def _sign(g, inside):
    """value, type, damage, editor's marks, cuneiform character of one sign."""
    value = next((g[k] for k in ("v", "s", "form", "r") if k in g), "x" if "x" in g else g.get("p", ""))
    if any(k in g for k in ("n", "r", "t", "sexified")): kind = "number"
    elif g.get("x") or g.get("v") == "x": kind = "unknown"
    elif g.get("role") == "logo" or "s" in g: kind = "logogram"
    elif "v" in g: kind = "syllabic"
    elif "form" in g: kind = "logogram" if g["form"][:1].isupper() else "syllabic"
    else: kind = "unknown"
    if inside and kind not in ("number", "unknown") or inside == "determinative" and kind == "unknown": kind = inside
    return value, kind, g["break"] if g.get("break") in ("missing", "damaged") else "none", "".join(m for k, m in (("queried", "?"), ("gdl_collated", "*"), ("gdl_em", "!")) if g.get(k)), g.get("utf8")


def signs(g, inside=None):
    if isinstance(g, list): return [s for x in g for s in signs(x, inside)]
    if not isinstance(g, dict): return []
    inside = {"semantic": "determinative", "phonetic": "phonetic complement"}.get(g.get("det"), inside); parts = [g[k] for k in ("seq", "group", "gdl") if k in g]
    return [s for p in parts for s in signs(p, inside)] if parts else [_sign(g, inside)]


def _nodes(n):
    """The line starts and words of a text, in order. Where the editor left two analyses open, the first."""
    if isinstance(n, list):
        for x in n: yield from _nodes(x)
    elif isinstance(n, dict):
        if n.get("node") == "l": yield n
        elif n.get("node") == "ll": yield from [x for x in n.get("choices", n.get("cdl", [])) if isinstance(x, dict) and x.get("node") == "l"][:1]
        else:
            if n.get("node") == "d" and n.get("type") == "line-start": yield n
            yield from _nodes(n.get("cdl", []))


def read_text(doc, project):
    key = ["oracc", project, doc.get("textid")]; W, S, line, at = [], [], None, 0
    for n in _nodes(doc.get("cdl", [])):
        if n["node"] == "d": line, at = n.get("label"), 0; continue
        f = n.get("f", {}); ref = n.get("ref"); again = bool(ref and W and W[-1][4] == ref); s = [] if again else signs(f.get("gdl", [])); marks = {x[2] for x in s}
        if again: at -= 1
        damage = W[-1][-1] if again else next((d for d in ("missing", "damaged") if d in marks), "none")
        S += [key + [len(W), i, *x] for i, x in enumerate(s)]; W.append(key + [len(W), ref, line, at] + [f.get(k) for k in ("form", "cf", "gw", "pos", "sense", "norm", "lang")] + [damage]); at += 1
    return W, S


# ---------- projects ----------
def read_project(path, project):
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist()); js = lambda n: json.loads(z.read(f"{project}/{n}.json")) if f"{project}/{n}.json" in names else {}
        when = js("metadata").get("UTC-timestamp"); cat = js("catalogue").get("members", {}); W, S, done = [], [], set()
        for n in sorted(names):
            m = re.fullmatch(re.escape(project) + r"/corpusjson/([^/]+)\.json", n)
            if not m: continue
            try: doc = json.loads(z.read(n))
            except ValueError: continue                                        # Oracc ships some empty files
            w, s = read_text(doc, project); W += w; S += s; done.add(m[1])
    T = [["oracc", project, t, *(c.get(k) for k in CATALOGUE.values()), when, t in done, None, json.dumps(c, ensure_ascii=False)] for t, c in cat.items()]
    T += [["oracc", project, t, *[None] * len(CATALOGUE), when, True, None, None] for t in sorted(done - set(cat))]
    return {k: pd.DataFrame(v, columns=COLUMNS[k]) for k, v in (("texts", T), ("words", W), ("signs", S))}


TWICE = re.compile(r"edited twice in the SAA series: SAA (\d+) (\d+) \((\w+)\) and SAA (\d+) (\d+) \((\w+)\)")


def load(projects, cache):
    parts = [read_project(fetch(p, cache), p) for p in projects]; t = {k: pd.concat([p[k] for p in parts], ignore_index=True) for k in COLUMNS}; T = t["texts"]
    have = set(T.text_id[T.has_edition]); old = {}
    for m in filter(None, map(TWICE.search, T.raw.dropna())):
        a, b = sorted([(int(m[1]), int(m[2]), m[3]), (int(m[4]), int(m[5]), m[6])])
        if b[2] in have: old[a[2]] = b[2]
    T["superseded_by"] = T.text_id.map(old)
    for k in ("words", "signs"): t[k] = t[k][~t[k].text_id.isin(old)]
    order = {p: i for i, p in enumerate(projects)}; full = set(zip(t["words"].project, t["words"].text_id)); keep = {}
    for p, x in sorted(zip(T.project, T.text_id), key=lambda y: (y not in full, order[y[0]])): keep.setdefault(x, p)      # with words first, then as listed
    return {k: d[d.project == d.text_id.map(keep)].reset_index(drop=True) for k, d in t.items()}


def save(tables, folder):
    os.makedirs(folder, exist_ok=True)
    for k, d in tables.items(): d.to_parquet(os.path.join(folder, f"{k}.parquet"), index=False)
