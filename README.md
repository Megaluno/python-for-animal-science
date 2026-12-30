# Python for Animal Science

[Read the interactive book](https://megaluno.github.io/python-for-animal-science/) · [Course map](https://megaluno.github.io/python-for-animal-science/roadmap.html)

45 modules connect programming to breeding, genetics, nutrition, production, health, behaviour and precision livestock. The first 17 cover Python and data, 18–30 develop the mathematics, and 31–45 apply machine learning. Each module has three projects. Colab companions live in downloads. The milk forecast notebook and its worked edition include an independent five-stage project.

## Build and check

Use Python 3.12 and Quarto 1.8.26. From this directory in a virtual environment run

```sh
python -m pip install -r requirements.txt
python scripts/build.py
python scripts/validate.py
quarto render
python scripts/check_site.py
node scripts/reader.cjs
python -m http.server 8000 --directory docs
```

Open http://localhost:8000/. The optional Node step packs an independent reader into docs/reader.html for direct opening. Its Python runtime and MathJax still download over the internet. The initial Python download requires an internet connection. Set GitHub Pages to GitHub Actions. A push to main runs the checks, renders the book and deploys the resulting docs folder. The workflow never needs a personal token.

Edit `src/*.txt` for lessons. Numbered Quarto files and `assets/manifest.json` are generated. Keep exercise IDs stable because draft and completion records use them. Validation runs each reference solution, rejects the unfinished starter and checks all examples, including intentional errors. Use `python scripts/validate.py 39` to check one module.

```text
@ex example-1 | easy | Count animals
Return the number of tags.
@code
def count(tags):
    # Include every entry
    pass
@test
assert count([]) == 0
assert count(["A", "B"]) == 2
@hint
Look up len.
@sol
def count(tags):
    return len(tags)
@why
Each list entry is one observation.
@end
```

Examples use `@run` through `@end`. Exercises have fresh namespaces and may include `@setup`. Tests are visible to learners and run locally in a Web Worker. This is formative feedback, unsuitable for secure exams. Drafts are stored on this device. Use only your own progress backups. Use synthetic data in exercises and cloud notebooks.

The practice data are in `data/`. Source textbooks, private videos and teaching archives are excluded. See LICENSE for text and CodeMirror licensing.
