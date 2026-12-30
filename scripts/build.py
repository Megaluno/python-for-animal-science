"""src/*.txt (compact lesson files) -> *.qmd, plus the exercise manifest.

Markup:  @ex id | level | title ... @code ... @test ... @setup ... @hint ... @sol ... @why ... @end
         @run ... @end   an example the reader can edit and run  (@run! = an error is expected)
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def parse(text):
    """Yield ('md', text), ('run', code, may_fail) and ('ex', dict)."""
    lines, i, md = text.split("\n"), 0, []
    while i < len(lines):
        s = lines[i]
        if s.startswith("@run"):
            yield "md", "\n".join(md); md = []
            code = []; i += 1
            while lines[i] != "@end": code.append(lines[i]); i += 1
            yield "run", "\n".join(code), s.startswith("@run!")
        elif s.startswith("@ex "):
            yield "md", "\n".join(md); md = []
            eid, level, title = [x.strip() for x in s[4:].split("|", 2)]
            ex = {"id": eid, "level": level, "title": title, "prompt": "", "code": "", "test": "", "setup": "", "hints": [], "sol": "", "why": ""}
            key, buf = "prompt", []
            def close():
                t = "\n".join(buf).strip("\n")
                if key == "hint": ex["hints"].append(t)
                else: ex[key] = t
            i += 1
            while lines[i] != "@end":
                m = re.fullmatch(r"@(code|test|setup|hint|sol|why)", lines[i])
                if m: close(); key, buf = m[1], []
                else: buf.append(lines[i])
                i += 1
            close()
            if not any(line.strip().startswith("#") for line in ex["code"].splitlines()):
                ex["code"] = "# " + ex["title"] + "\n" + ex["code"]
            yield "ex", ex
        else:
            md.append(s)
        i += 1
    yield "md", "\n".join(md)


def block(cls, code):
    fence = "````" if "```" in code else "```"
    return f"{fence}{{.python {cls}}}\n{code}\n{fence}\n"


def to_qmd(text):
    out, ids = [], []
    for part in parse(text):
        if part[0] == "md": out.append(part[1])
        elif part[0] == "run": out.append("\n" + block(".run", part[1]))
        else:
            e = part[1]; ids.append(e["id"]); title = e["title"].replace('"', "'")
            s = [f'\n:::: {{#{e["id"]} .exercise level="{e["level"]}" title="{title}"}}\n', e["prompt"], ""]
            if e["setup"]: s.append(block(".setup", e["setup"]))
            s += [block(".starter", e["code"]), block(".tests", e["test"])]
            s += [f"::: {{.hint}}\n{h}\n:::\n" for h in e["hints"]]
            s.append(f'::: {{.solution}}\n```python\n{e["sol"]}\n```\n\n{e["why"]}\n:::\n\n::::\n')
            out.append("\n".join(s))
    return "\n".join(out), ids


if __name__ == "__main__":
    manifest = []
    for f in sorted((ROOT / "src").glob("*.txt"), key=lambda p: (p.stem[:2], "practice" in p.stem)):
        qmd, ids = to_qmd(f.read_text(encoding="utf8"))
        (ROOT / f"{f.stem}.qmd").write_text(qmd, encoding="utf8")
        title = re.search(r"^# (.+?)(?: \{.*\})?$", qmd, re.M)[1]
        if ids: manifest.append({"page": f.stem + ".html", "title": title, "ids": ids})
    allids = [i for p in manifest for i in p["ids"]]
    dup = {i for i in allids if allids.count(i) > 1}
    if dup: sys.exit(f"duplicate exercise ids: {dup}")
    (ROOT / "assets" / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False))
    print(len(manifest), "pages with exercises,", len(allids), "exercises")
