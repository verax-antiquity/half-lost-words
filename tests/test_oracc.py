import json, zipfile
from guesser import oracc


def zipped(cache, project, texts, notes={}):
    (cache / "oracc").mkdir(exist_ok=True)
    with zipfile.ZipFile(cache / "oracc" / (project.replace("/", "-") + ".zip"), "w") as z:
        z.writestr(f"{project}/catalogue.json", json.dumps({"members": {t: {"genre": "Letter", **notes.get(t, {})} for t in texts}}))
        for t, cdl in texts.items():
            if cdl: z.writestr(f"{project}/corpusjson/{t}.json", json.dumps({"textid": t, "cdl": cdl}))


def word(ref, form, *signs, **f): return {"node": "l", "ref": ref, "f": {"form": form, "cf": form, "lang": "akk", "gdl": list(signs), **f}}
def line(label): return {"node": "d", "type": "line-start", "label": label}


def test_words_and_signs(tmp_path):
    cdl = [line("o 1"), word("a", "x", {"v": "a", "break": "damaged"}, {"det": "semantic", "seq": [{"s": "KI", "break": "missing", "queried": 1}]}), word("a", "y"), {"node": "ll", "choices": [word("b", "z", {"n": "1"}), word("b", "no")]}, line("o 2"), {"node": "c", "cdl": [word("c", "w", {"s": "LUGAL"})]}]
    zipped(tmp_path, "p", {"P1": cdl}); t = oracc.load(["p"], str(tmp_path)); w, s = t["words"], t["signs"]
    assert list(w.form) == ["x", "y", "z", "w"] and list(w.word_index) == [0, 1, 2, 3] and list(w.position) == [0, 0, 1, 0] and list(w.line_ref) == ["o 1"] * 3 + ["o 2"] and list(w.damage) == ["missing", "missing", "none", "none"]
    assert s[["word_index", "sign_value", "sign_type", "damage", "flags"]].values.tolist() == [[0, "a", "syllabic", "damaged", ""], [0, "KI", "determinative", "missing", "?"], [2, "", "number", "none", ""], [3, "LUGAL", "logogram", "none", ""]]


def test_each_tablet_once(tmp_path):
    a, b = [word("a", "first")], [word("a", "second")]; zipped(tmp_path, "p", {"P1": a, "P2": None}); zipped(tmp_path, "q", {"P1": b, "P2": b}); t = oracc.load(["p", "q"], str(tmp_path)); assert sorted(zip(t["words"].project, t["words"].text_id)) == [("p", "P1"), ("q", "P2")] and len(t["texts"]) == 2


def test_later_edition_only(tmp_path):
    n = {"notes": "edited twice in the SAA series: SAA 5 10 (P1) and SAA 19 20 (P2)"}; zipped(tmp_path, "saao/saa05", {"P1": [word("a", "old")]}, {"P1": n}); assert len(oracc.load(["saao/saa05"], str(tmp_path))["words"]) == 1
    zipped(tmp_path, "saao/saa19", {"P2": [word("a", "new")]}); t = oracc.load(["saao/saa05", "saao/saa19"], str(tmp_path)); assert list(t["words"].form) == ["new"] and t["texts"].set_index("text_id").superseded_by["P1"] == "P2"
