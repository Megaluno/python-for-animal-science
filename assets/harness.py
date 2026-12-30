"""Checker used by every exercise in the book (runs inside the reader's browser).

Tests are ordinary `assert` lines. Each one becomes a row that shows the call,
the expected value and what the student's code really gave.
"""
import ast
import builtins
import contextlib
import io
import linecache
import sys
import traceback
import warnings

warnings.filterwarnings("ignore", message=".*non-interactive.*")

FRIENDLY = {
    "NameError": "Python does not know this name. Check the spelling, capital letters, and that the line creating it runs first.",
    "TypeError": "Two kinds of data do not fit together, or a function got the wrong number of inputs. Look at the types with type(x).",
    "ValueError": "The type is right but the value is not, for example int('NA').",
    "IndexError": "You asked for a position that does not exist. Positions start at 0, so the last one is len(x) - 1.",
    "KeyError": "This key is not in the dictionary. Use d.get(key, default), or test with 'key in d'.",
    "IndentationError": "The spaces at the start of a line are wrong. Use 4 spaces inside each block.",
    "SyntaxError": "Python could not read this line. Look for a missing colon, quote or bracket here or on the line above.",
    "AttributeError": "This object has no such method or attribute. If it says 'NoneType', a step before it returned nothing.",
    "ZeroDivisionError": "You divided by zero. Decide what should happen when the bottom of the fraction is 0.",
    "RecursionError": "The function keeps calling itself. Check the base case, the input where it must stop.",
    "FileNotFoundError": "There is no file with that name here. The practice files live in the 'data/' folder.",
    "ModuleNotFoundError": "This library is not available in the browser. Check the spelling.",
    "UnboundLocalError": "Inside a function you used a variable before giving it a value there.",
    "NotImplementedError": "This part is still waiting for your code.",
}


def _short(value, limit=400):
    try:
        text = repr(value)
    except Exception as err:  # a broken __repr__ in student code
        text = f"<cannot display: {err}>"
    return text if len(text) <= limit else text[:limit] + " ..."


def explain(err, filename="<your code>"):
    """Turn an exception into a short, readable message with the line number."""
    name = type(err).__name__
    line = None
    if isinstance(err, SyntaxError):
        line = err.lineno
    else:
        for frame in traceback.extract_tb(err.__traceback__):
            if frame.filename == filename:
                line = frame.lineno
    where = f"line {line}: " if line else ""
    tip = FRIENDLY.get(name, "")
    if not tip:
        for base in type(err).__mro__:
            if base.__name__ in FRIENDLY:
                tip = FRIENDLY[base.__name__]
                break
    return {"error": f"{where}{name}: {err}", "tip": tip}


def _no_input(prompt=""):
    raise RuntimeError("input() cannot ask questions on this page. Put the value in a variable instead.")


def _exec(code, ns, filename="<your code>"):
    linecache.cache[filename] = (len(code), None, code.splitlines(True), filename)
    exec(compile(code, filename, "exec"), ns)


def _diagnose(got, expected):
    """Name the common near-misses."""
    if got is None and expected is not None:
        return "Your function returned None. Did you print the answer instead of using return?"
    if type(got) is not type(expected) and str(got) == str(expected):
        return f"The value looks right, but its type is {type(got).__name__} and it should be {type(expected).__name__}."
    if isinstance(got, str) and isinstance(expected, str):
        if got.strip() == expected.strip():
            return "Only the spaces or line breaks differ."
        if got.lower() == expected.lower():
            return "Only capital and small letters differ."
    if isinstance(got, (int, float)) and isinstance(expected, (int, float)) and not isinstance(got, bool):
        if expected and abs(got - expected) <= abs(expected) * 0.01:
            return "Very close. Check the rounding."
    if isinstance(got, list) and isinstance(expected, list):
        try:
            if sorted(got) == sorted(expected):
                return "The right items, but in a different order."
        except TypeError:
            pass
    return ""


def raises(kind, func, *args, **kwargs):
    """True if func(*args) raises the given kind of error."""
    try:
        func(*args, **kwargs)
    except kind:
        return True
    except Exception:
        return False
    return False


def run_cell(code, ns):
    """Run an example cell. The last line shows its value, as in a notebook."""
    out = io.StringIO()
    result = {"ok": True, "stdout": "", "value": "", "html": ""}
    ns["input"] = _no_input
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        try:
            tree = ast.parse(code, "<your code>")
            last = None
            if tree.body and isinstance(tree.body[-1], ast.Expr):
                last = ast.Expression(tree.body.pop().value)
            linecache.cache["<your code>"] = (len(code), None, code.splitlines(True), "<your code>")
            exec(compile(tree, "<your code>", "exec"), ns)
            if last is not None:
                value = eval(compile(last, "<your code>", "eval"), ns)
                if value is not None:
                    if hasattr(value, "_repr_html_") and type(value).__module__.startswith("pandas"):
                        result["html"] = value._repr_html_()
                    elif type(value).__module__.startswith("matplotlib") or "matplotlib" in repr(type(value)):
                        pass
                    else:
                        result["value"] = _short(value, 4000)
        except BaseException as err:
            result["ok"] = False
            result.update(explain(err))
    result["stdout"] = out.getvalue()
    return result


def run_exercise(student, tests, setup=""):
    """Run the student's code, then every test. Returns rows for the page."""
    ns = {"__name__": "__exercise__", "input": _no_input}
    out = io.StringIO()
    rows = []
    result = {"rows": rows, "stdout": "", "passed": 0, "total": 0, "ok": False}

    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        try:
            if setup:
                with contextlib.redirect_stdout(io.StringIO()):
                    _exec(setup, ns, "<setup>")
            _exec(student, ns)
        except BaseException as err:
            result["stdout"] = out.getvalue()
            result.update(explain(err))
            return result
    result["stdout"] = out.getvalue()
    printed_text = result["stdout"].strip()

    def add(ok, label, got="", expected="", msg=""):
        rows.append({"ok": bool(ok), "label": label, "got": got, "expected": expected, "msg": msg})

    def crash(label, err):
        info = explain(err)
        add(False, label, msg=f"{info['error']}. {info['tip']}")

    def check(func, cases, multi=False):
        """For tasks where the function prints its answer."""
        for args, expected in cases:
            call = args if multi else (args,)
            label = f"{func.__name__}({', '.join(_short(a, 120) for a in call)}) prints"
            buf = io.StringIO()
            try:
                with contextlib.redirect_stdout(buf):
                    back = func(*call)
            except BaseException as err:
                crash(label, err)
                continue
            got, want = buf.getvalue().strip(), str(expected).strip()
            msg = ""
            if got != want:
                if not got and back is not None:
                    msg = "You returned the answer. This task asks you to print it."
                elif not got:
                    msg = "Nothing was printed."
                else:
                    msg = _diagnose(got, want)
            add(got == want, label, _short(got), _short(want), msg)

    ns.update(check=check, raises=raises, printed=lambda: printed_text, source=student)
    sink = io.StringIO()
    tree = ast.parse(tests)
    with contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
        for node in tree.body:
            text = ast.get_source_segment(tests, node)
            if not isinstance(node, ast.Assert):
                try:
                    exec(compile(ast.Module([node], []), "<tests>", "exec"), ns)
                except AssertionError as err:
                    add(False, text.splitlines()[0][:160], msg=str(err))
                except BaseException as err:
                    crash(text.splitlines()[0][:160], err)
                continue
            note = ""
            try:
                test = node.test
                if node.msg is not None:
                    note = str(eval(compile(ast.Expression(node.msg), "<tests>", "eval"), ns))
                if isinstance(test, ast.Compare) and len(test.ops) == 1 and isinstance(test.ops[0], (ast.Eq, ast.Is)):
                    left = ast.get_source_segment(tests, test.left)
                    got = eval(compile(ast.Expression(test.left), "<tests>", "eval"), ns)
                    want = eval(compile(ast.Expression(test.comparators[0]), "<tests>", "eval"), ns)
                    ok = got is want if isinstance(test.ops[0], ast.Is) else bool(got == want)
                    add(ok, note or ("the text your code prints" if left == "printed()" else left), _short(got), _short(want), "" if ok else _diagnose(got, want))
                else:
                    ok = bool(eval(compile(ast.Expression(test), "<tests>", "eval"), ns))
                    add(ok, note or ast.get_source_segment(tests, test), msg="" if ok else "This should be true, but it is not.")
            except BaseException as err:
                crash(note or text[:160], err)

    result["total"] = len(rows)
    result["passed"] = sum(r["ok"] for r in rows)
    result["ok"] = result["passed"] == result["total"] and result["total"] > 0
    return result


def take_figures():
    """Collect open matplotlib figures as PNG text, then close them."""
    if "matplotlib.pyplot" not in sys.modules:
        return []
    import base64
    plt = sys.modules["matplotlib.pyplot"]
    images = []
    for number in plt.get_fignums():
        fig = plt.figure(number)
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=110, bbox_inches="tight")
        images.append(base64.b64encode(buf.getvalue()).decode())
    plt.close("all")
    return images
