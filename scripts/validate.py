"""Prove every exercise: the solution passes, the starter does not, every example runs."""
import os
import shutil
import sys
import tempfile
from pathlib import Path
os.environ["MPLBACKEND"] = "Agg"
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "assets"), str(ROOT / "scripts")]
import harness
from build import parse

bad = n_ex = n_run = 0
only = sys.argv[1:]
for f in sorted((ROOT / "src").glob("*.txt")):
    if only and not any(o in f.stem for o in only): continue
    tmp = tempfile.mkdtemp(); shutil.copytree(ROOT / "data", tmp + "/data"); os.chdir(tmp)
    ns = {"__name__": "__main__"}
    for part in parse(f.read_text(encoding="utf8")):
        if part[0] == "run":
            n_run += 1; r = harness.run_cell(part[1], ns); harness.take_figures()
            if r["ok"] == part[2]:
                bad += 1; print(f"EXAMPLE {f.stem}: {r.get('error', 'expected an error, none came')}\n   {part[1][:200]!r}")
        elif part[0] == "ex":
            n_ex += 1; e = part[1]
            r = harness.run_exercise(e["sol"], e["test"], e["setup"]); harness.take_figures()
            if not r["ok"]:
                bad += 1; print(f"SOLUTION {e['id']}: {r.get('error', '')}", [x for x in r["rows"] if not x["ok"]][:2])
            r = harness.run_exercise(e["code"], e["test"], e["setup"]); harness.take_figures()
            if r["ok"]: bad += 1; print(f"STARTER ALREADY PASSES {e['id']}")
            if not e["hints"] : bad += 1; print("NO HINT", e["id"])
            if not e["why"]: bad += 1; print("NO WHY", e["id"])
print(f"{n_ex} exercises, {n_run} examples, {bad} problems"); sys.exit(bad > 0)
