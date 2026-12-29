"""cuneiload: load Oracc cuneiform corpora into three tables (texts, words, signs).

    from cuneiload import oracc, text
    oracc.list_projects()                          # what can be downloaded
    t = oracc.load(["rinap/rinap4", "saao/saa01"])  # dict of pandas DataFrames
    t["texts"], t["words"], t["signs"]
    text.plain_text(t, "P224395", field="lemma")    # one text as plain lines
    oracc.glossary("saao/saa01")                    # headwords and their spellings
    oracc.versions(t)                               # Oracc build date per project, to cite
"""
__version__ = "1.0.0"
from .schema import TEXTS, WORDS, SIGNS, SIGN_TYPES, validate
