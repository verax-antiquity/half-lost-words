"""Text labels added on top of the catalogue.

broad_genre: one shared genre list across Oracc projects (approved by the owner 2026-12-22; may be split further later).

Oracc projects name genres differently. `broad_genre` maps each project's label to one of 11 broad genres.
Where a text has no `genre`, the catalogue's `genres` field (used by e.g. aemw/ugarit, ccpo) is used instead.
The original label stays in `genre`; this only adds `genre_broad`."""
import json
import pandas as pd

BROAD = {
    "Letter": ["Administrative Letter", "letter", "Letter", "Scholarly Letter", "Priestly Letter"],
    "Legal": ["Legal", "Legal Transaction", "Grant", "Decree", "Appointment", "Gift", "Votive Donation"],
    "Administrative": ["Administrative Record", "Administrative", "administrative"],
    "Royal Inscription": ["Royal Inscription", "Royal/Monumental"],
    "Treaty": ["Treaty"],
    "Divination": ["Extispicy Query", "Extispicy Report", "Astrological Report", "Omen", "Astrological",
                   "Divination", "Hemerological", "Prophecy"],
    "Ritual and Incantation": ["Royal Ritual", "Ritual", "Ritual Text", "Incantation-Ritual", "incantation-Ritual",
                               "Incantation", "Prayer/Incantation", "Prayer", "Hymn-Prayer", "Blessings"],
    "Scholarly": ["Scholarly", "scholarly", "Commentary", "Medical", "Mathematical", "Astronomical", "Scientific",
                  "Scholarly or scientific", "Lexical", "Lexical Text", "School", "School Text"],
    "Literary": ["Literary", "Literary Work", "Literary Text"],
    "Historical": ["Historical", "Historical Text", "Eponym Chronicle", "Eponym List"],
}
LOOKUP = {lab.lower(): b for b, labs in BROAD.items() for lab in labs}


def catalogue_genre(raw):
    if not isinstance(raw, str): return None
    g = json.loads(raw).get("genres")
    return g if isinstance(g, str) and g else None


def broad_genre(texts):
    """Return texts with `genre_broad` (None when the label is unmapped, e.g. 'Uncertain')."""
    g = texts.genre.where(texts.genre.notna(), texts.raw.map(catalogue_genre))
    return texts.assign(genre_broad=g.fillna("").str.lower().map(LOOKUP))


BILINGUAL_MIN = 0.10


def bilingual(words, texts=None):
    """Texts where at least 10% of lemmatised words are Sumerian (sux*) as well as some Akkadian: mostly
    interlinear Sumerian-Akkadian texts, whose Akkadian lines translate the Sumerian and are spelled out.
    Pass `texts` to leave administrative records unflagged: they mix in Sumerian terms but translate nothing."""
    w = words[words.lemma.notna()]
    lang = w.language.fillna("")
    g = pd.DataFrame({"text_id": w.text_id, "sux": lang.str.startswith("sux"), "akk": lang.str.startswith("akk")})
    g = g.groupby("text_id").agg(sux=("sux", "mean"), akk=("akk", "any"))
    g["bilingual"] = (g.sux >= BILINGUAL_MIN) & g.akk
    if texts is not None:
        b = texts if "genre_broad" in texts else broad_genre(texts)
        g.loc[g.index.isin(b.text_id[b.genre_broad.eq("Administrative")]), "bilingual"] = False
    return g[["bilingual"]].reset_index()


# ---------- places ----------
# Oracc projects spell sites differently ("Kuyunjik (Nineveh)", "Nineveh (mod. Kuyunjik)", "Nineveh").
# place_name() gives one name per site: the ancient name where known. Owner approved merging, 2026-12-22.
PLACE_ALIASES = {
    "Nineveh": ["Kuyunjik (Nineveh)", "Nineveh (mod. Kuyunjik)", "Nineveh"],
    "Kalhu": ["Nimrud (Kalhu)", "Kalhu", "Nimrud"],
    "Assur": ["Qalat Sherqat (Assur)", "Assur", "Assur (mod. Qalat Sherqat)"],
    "Dur-Šarrukin": ["Khorsabad (Dur-Šarrukin)"],
    "Uruk": ["Uruk", "Warka (Uruk)", "Uruk (mod. Warka)"],
    "Babylon": ["Babylon (Bābili)", "Babylon"],
    "Huzirina": ["Huzirina", "Sultantepe (Huzirina)"],
    "Ugarit": ["Ugarit (mod. Ras Shamra)", "Ugarit"],
    "Sippar": ["Sippar-Yahrurum (mod. Tell Abu Habbah)", "Tell Abu Habbah (Sippar-Yahrurum)", "Sippar"],
    "Nippur": ["Nuffar (Nippur)", "Nippur", "Nippur (mod. Nuffar)"],
    "Borsippa": ["Birs Nimrud (Borsippa)", "Borsippa"],
    "Dur-Katlimmu": ["Tell Sheikh Hamad (Dur-Katlimmu)"],
    "Ma'allanate": ["unknown (Ma'allanate)"],
    "Marqasu": ["Kahramanmaraş  (Marqasu)", "Kahramanmaraş (Marqasu)"],
    "Kunalia": ["Tell Tayinat (Kunalia)"],
    "Guzana": ["Tell Halaf (Guzana)"],
    "Imgur-Enlil": ["Balawat (Imgur-Enlil)"],
    "Tarbisu": ["Tell Sherif Khan (Tarbisu)"],
    "Kišesim": ["Najafabad (Kišesim)"],
    "Sam'al": ["Zinčirli (Samal)"],
    "Sur-marrati": ["Samarra (Sur-marrati)"],
    "Šibaniba": ["Tell Billa (Šibaniba)"],
    "Til Barsip": ["Tell Ahmar (Til Barsip)"],
    "Tušhan": ["Ziyaret Tepe (Tušhan)"],
    "Melid": ["Arslantepe (Melidu)"],
    "Carchemish": ["Europos (Carchemish)"],
    "Burmarina": ["Tell Shiukh Fawqani (Burmarina)"],
    "Hadatu": ["Arslan Tash (Ḫadatu)"],
    "Me-Turan": ["Tell Haddad (Me-Turan)"],
    "Ur": ["Ur (mod. Tell Muqayyar)", "Ur"],
}
UNKNOWN_PLACES = {"unclear", "Various", "Unknown location", "uncertain (mod. uncertain)", "uncertain",
                  "Nippur? Sippar", "Babylonia", "Luristan", "Egypt"}
# Coordinates (lat, lon) for major sites the catalogues leave blank. Approximate, from standard gazetteers;
# marked coord_source="added" so they can be told apart from Oracc's own (coord_source="oracc").
ADDED_COORDS = {
    "Ugarit": (35.602, 35.782), "Byblos": (34.119, 35.646), "Tyre": (33.271, 35.196),
    "Dur-Katlimmu": (35.633, 40.738), "Guzana": (36.827, 40.038), "Kunalia": (36.249, 36.375),
    "Marqasu": (37.585, 36.937), "Larsa": (31.285, 46.050), "Jerusalem": (31.778, 35.235),
    "Megiddo": (32.585, 35.185), "Kiš": (32.541, 44.604), "Ur": (30.962, 46.103), "Sidon": (33.563, 35.371),
    "Beirut": (33.896, 35.502), "Ashkelon": (31.664, 34.547), "Gezer": (31.859, 34.920), "Akko": (32.921, 35.069),
    "Hazor": (33.017, 35.568), "Lachish": (31.565, 34.849), "Qaṭna": (34.835, 36.866), "Tušhan": (37.861, 40.993),
}
_LOOKUP_PLACE = {a: k for k, al in PLACE_ALIASES.items() for a in al}


def place_name(raw):
    if not isinstance(raw, str) or not raw.strip() or raw in UNKNOWN_PLACES: return None
    return _LOOKUP_PLACE.get(raw, raw.strip())


def places(texts):
    """Add `place` (one name per site) and `place_lat`, `place_lon`, `coord_source` to texts.
    Expects `lat`/`lon` columns from the catalogue where it has them (atlas.build.enrich_texts adds these)."""
    t = texts.assign(place=texts.provenience.map(place_name))
    have = t.dropna(subset=["lat", "lon"]) if {"lat", "lon"} <= set(t) else t.iloc[:0]
    known = have.groupby("place")[["lat", "lon"]].first()
    lat = t.place.map(known.lat); lon = t.place.map(known.lon)
    src = pd.Series(["oracc" if pd.notna(x) else None for x in lat], index=t.index, dtype=object)
    for i, p in t.place.items():
        if pd.isna(lat[i]) and p in ADDED_COORDS:
            lat[i], lon[i] = ADDED_COORDS[p]; src[i] = "added"
    return t.assign(place_lat=lat, place_lon=lon, coord_source=src)
