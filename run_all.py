"""Runs the study from Oracc's files to the paper's figures. Finished steps are skipped, so it can be stopped and started again.
    python3 run_all.py main                the confirming test and the first test, as scored, mended, and checked
    python3 run_all.py full                also every other set of words and the five other kinds of text
Options: --cache DIR (downloaded Oracc files, default cache), --work DIR (default work), --list (show the steps only)"""
import argparse, os, pathlib, shutil, subprocess, sys, time

ROOT = pathlib.Path(__file__).resolve().parent
GROUPS = "assyrian_royal hellenistic_legal midbab_letters assyrian_legal babylonian_royal".split()


def steps(W, cache):
    """(name, set, files made, command: module and arguments, or a pair of paths to copy)"""
    T, P, H, S = f"{W}/tables", f"{W}/bg/prep.pkl", f"{W}/wh/whole.pkl", f"{W}/g05/data.pkl"; C, F = f"{W}/confirm", f"{W}/fix"; tests = lambda d, *a: [(f"{d} {k}", s, f"{d}/c_{k}.pkl", ["breaks_confirm", "build", d, k]) for k, s in a]
    out = [("tables", "main", f"{T}/words.parquet", ["prepare", "tables", ROOT / "data/projects.txt", cache, T]), ("signs", "main", S, ["prepare", "signs", T, ROOT / "data/sign_labels.json", S]), ("words", "main", P, ["prepare", "words", T, f"{W}/bg"]), ("split", "main", H, ["prepare", "split", ROOT / "data/draws.json", f"{W}/wh"]),
           ("first test: words", "main", f"{W}/br/breaks.pkl", ["breaks", "prep", T, P, H, S, f"{W}/br", ROOT / "data/draws.json"]), ("first test: tuning", "main", f"{W}/br/breaks_tune.pkl", ["breaks", "look", f"{W}/br", "tune"]), ("first test: settings", "main", f"{W}/br/fit.pkl", ["breaks_score", "tune", f"{W}/br"]), ("words damaged by us", "main", f"{W}/gate/fresh/breaks.pkl", ["breaks_gates", "fresh", T, P, H, S, f"{W}/gate/fresh", ROOT / "data/draws.json"]),
           ("first test: build", "main", f"{W}/br/breaks_test.pkl", ["breaks", "look", f"{W}/br", "test"]), ("FIRST TEST, as scored", "main", f"{W}/br/result.csv", ["breaks_score", "test", f"{W}/br"]),
           ("confirming test: words", "main", f"{C}/confirm.pkl", ["breaks_confirm", "prep", W, T, C])] + tests(C, ("tune", "main")) + [("confirming test: settings", "main", f"{C}/fit.pkl", ["breaks_confirm", "fit", C])] + tests(C, ("stock", "main"), ("main", "main")) + [("CONFIRMING TEST, as scored", "main", f"{C}/result.pkl", ["breaks_confirm", "test", C]),
           ("mend: confirming test", "main", f"{F}/confirm/confirm.pkl", ["split_fix", "confirm", T, C, f"{F}/confirm"]), ("keep its settings", "main", f"{F}/confirm/fit.pkl", (f"{C}/fit.pkl", f"{F}/confirm/fit.pkl"))] + tests(f"{F}/confirm", ("main", "main"), ("tune", "main"), ("stock", "main")) + [("confirming test, mended", "main", f"{F}/confirm/result.pkl", ["breaks_confirm", "test", f"{F}/confirm"]),
           ("mend: first test", "main", f"{F}/real/breaks.pkl", ["split_fix", "study", T, f"{W}/br", f"{F}/real"]), ("keep the first test's settings", "main", f"{F}/real/fit.pkl", (f"{W}/br/fit.pkl", f"{F}/real/fit.pkl")), ("first test, mended: build", "main", f"{F}/real/breaks_test.pkl", ["breaks_gates", "build", f"{F}/real", f"{F}/real", "test"]), ("first test, mended", "main", f"{F}/real/result.csv", ["breaks_score", "test", f"{F}/real"])]
    out += tests(f"{F}/confirm", ("clean", "full"), ("none", "full"), ("old", "full"), ("one", "full")) + [("mend: words damaged by us", "full", f"{F}/fresh/breaks.pkl", ["split_fix", "study", T, f"{W}/gate/fresh", f"{F}/fresh"]), ("first test, mended: tuning", "full", f"{F}/real/breaks_tune.pkl", ["breaks_gates", "build", f"{F}/real", f"{F}/real", "tune"]), ("words damaged by us, mended", "full", f"{F}/fresh/breaks_tune.pkl", ["breaks_gates", "build", f"{F}/fresh", f"{F}/fresh", "tune"])]
    out += [(f"stricter penalties: {n}", "full", f"{F}/strict/{n}.pkl", ["breaks_strict", "fit", f"{F}/{d}", p, f"{F}/strict/{n}.pkl"]) for d, p, n in (("real", "tune", "tune"), ("real", "test", "real"), ("fresh", "tune", "fresh"))] + [("other texts: words", "full", f"{W}/tr/{GROUPS[-1]}/breaks.pkl", ["travel", "prep", T, P, S, f"{W}/br/fit.pkl", f"{W}/tr", f"{W}/br/breaks.pkl"])]
    for g in GROUPS: out += [(f"mend: {g}", "full", f"{F}/tr/{g}/breaks.pkl", ["split_fix", "study", T, f"{W}/tr/{g}", f"{F}/tr/{g}"]), (f"settings: {g}", "full", f"{F}/tr/{g}/fit.pkl", (f"{W}/br/fit.pkl", f"{F}/tr/{g}/fit.pkl")), (f"other texts: {g}", "full", f"{F}/tr/{g}/breaks_test.pkl", ["breaks_gates", "build", f"{F}/tr/{g}", f"{F}/tr/{g}", "test"])]
    out += [("OTHER TEXTS, mended", "full", f"{F}/tr/all.csv", ["travel", "score", f"{F}/tr"])] + [(f"stricter penalties: {g}", "full", f"{F}/tr/{g}/strict.pkl", ["breaks_strict", "fit", f"{F}/tr/{g}", "test", f"{F}/tr/{g}/strict.pkl"]) for g in GROUPS]
    log = lambda n, *c: (f"log: {n}", "full", f"{W}/log/{n}.txt", list(c)); X = f"{F}/confirm"
    return out + [log("dull_world", "breaks_confirm", "check", C), log("confirm_checks", "breaks_confirm_more", X), log("confirm_attack", "breaks_confirm_attack", X, S), log("confirm_round4", "breaks_confirm_round4", X, T), log("first_checks", "breaks_checks", f"{F}/real", T), log("first_strict", "breaks_strict", "score", f"{F}/strict", f"{F}/real", f"{F}/fresh"), log("first_round3", "breaks_round3", f"{F}/strict", f"{F}/real", f"{F}/fresh", T), log("first_review", "breaks_review", f"{F}/real"), log("travel_checks", "travel_checks", f"{F}/tr"), log("travel_strict", "travel_strict", f"{F}/strict/tune.pkl", f"{F}/tr")] + [log("vary_" + v.replace("=", "_"), "breaks_vary", f"{F}/real", v) for v in ("hard=.001", "hard=.05", "soft=.02", "hidden")]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("what", choices=("main", "full")); ap.add_argument("--cache", default="cache"); ap.add_argument("--work", default="work"); ap.add_argument("--list", action="store_true"); a = ap.parse_args()
    W = str(pathlib.Path(a.work).resolve()); env = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "OMP_NUM_THREADS": "1", "PYTHONHASHSEED": "0", "FIRST_FIT": f"{W}/br"}; todo = [s for s in steps(W, str(pathlib.Path(a.cache).resolve())) if a.what == "full" or s[1] == "main"]
    for name, _, made, cmd in todo:
        made = pathlib.Path(made); name = name.replace(W + "/", "")
        if a.list: print("done" if made.exists() else "    ", name); continue
        if made.exists(): continue
        made.parent.mkdir(parents=True, exist_ok=True); t = time.time(); print(f"{time.strftime('%H:%M:%S')} {name}", flush=True)
        if isinstance(cmd, tuple): shutil.copy(*cmd); continue
        c = [sys.executable, "-W", "ignore", "-m", "guesser." + cmd[0], *map(str, cmd[1:])]
        if name.startswith("log: "):
            part = made.with_suffix(".part")
            with open(part, "w") as f: subprocess.run(c, env=env, check=True, stdout=f)
            part.rename(made)
        else: subprocess.run(c, env=env, check=True)
        print(f"         {time.time() - t:.0f} s", flush=True)
    if not a.list: sys.exit(subprocess.run([sys.executable, "-W", "ignore", "-m", "guesser.figures", W], env=env).returncode)


if __name__ == "__main__": main()
