// Turns the book's code blocks into editors, and each .exercise into a self-checking task.
(() => {
  const base = new URL(".", document.currentScript.src);
  const page = location.pathname.split("/").pop() || "index.html";
  const LIMIT = 25000; // ms of real run time before we stop the code
  const store = {
    get(k, d) { try { return JSON.parse(localStorage.getItem("pyabg:" + k)) ?? d; } catch { return d; } },
    set(k, v) { try { localStorage.setItem("pyabg:" + k, JSON.stringify(v)); } catch { /* private window */ } },
    del(k) { try { localStorage.removeItem("pyabg:" + k); } catch { /* private window */ } }
  };
  const el = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; };
  const shell = (n) => (n && n.closest(".code-copy-outer-scaffold")) || n; // Quarto wraps code blocks for its copy button
  const codeOf = (n) => (n ? (n.querySelector("code") || n).textContent.replace(/\n$/, "") : "");

  // ---------- talking to Python ----------
  let worker = null, job = null, count = 0, timer = null, isReady = false;
  const queue = [];
  // A cold download of Python or a scientific package can take several minutes.
  // Keep the execution deadline separate. Only the worker's started event arms it.
  function loading(message) {
    clearTimeout(timer);
    job.status(message);
    timer = setTimeout(() => {
      job.status(message + " Still downloading. Large packages may take a few minutes on a slow connection.");
      timer = setTimeout(() => stop("Download timed out. Check your connection and try again."), 570000);
    }, 30000);
  }
  function start() {
    isReady = false;
    worker = new Worker(new URL("worker.js", base));
    worker.onmessage = ({ data: m }) => {
      if (m.type === "ready") { isReady = true; if (job) loading("Preparing Python…"); }
      if (m.type === "fatal") { stop("Python could not start. Check your connection and try again."); }
      if (m.type === "status" && job) loading(m.text);
      if (m.type === "started" && job) { job.status("Running…"); clearTimeout(timer); timer = setTimeout(() => stop("Your code ran for 25 seconds without finishing. Look for a loop that never ends."), LIMIT); }
      if (m.type === "result" && job && m.id === job.id) { clearTimeout(timer); const j = job; job = null; j.done(m.result); next(); }
    };
    worker.onerror = () => stop("Python could not start. Check your internet connection, then reload the page.");
  }
  function fail(text) {
    clearTimeout(timer); const j = job; job = null;
    if (j) j.done({ rows: [], stdout: "", figures: [], ok: false, error: text, tip: "" });
    next();
  }
  function stop(text) { if (worker) worker.terminate(); worker = null; cells.forEach((c) => { c.ran = false; }); fail(text); }
  function next() {
    if (job || !queue.length) return;
    job = queue.shift();
    if (!worker) start();
    loading(isReady ? "Preparing Python…" : "Downloading Python for this lesson…");
    worker.postMessage({ ...job.message(), id: job.id });
  }
  function ask(message, status, done) {
    status("Waiting…");
    queue.push({ id: ++count, message, status, done }); next();
  }

  // ---------- shared pieces ----------
  function editor(host, code, label, onRun) {
    const cm = CodeMirror(host, {
      value: code, mode: "python", lineNumbers: true, lineWrapping: true, indentUnit: 4, viewportMargin: Infinity, matchBrackets: true, autoCloseBrackets: true,
      extraKeys: {
        Tab: (c) => (c.somethingSelected() ? c.indentSelection("add") : c.replaceSelection("    ")),
        "Shift-Tab": "indentLess", "Ctrl-Enter": onRun, "Cmd-Enter": onRun, "Shift-Enter": onRun,
        Esc: (c) => c.getInputField().blur()
      }
    });
    cm.getInputField().setAttribute("aria-label", label);
    return cm;
  }
  function button(text, cls, fn) { const b = el("button", "pc-btn " + cls, text); b.type = "button"; b.addEventListener("click", fn); return b; }
  function showOutput(box, r) {
    if (r.stdout) box.append(el("pre", "pc-out", r.stdout.replace(/\n$/, "")));
    if (r.value) box.append(el("pre", "pc-out", r.value));
    if (r.html) { const d = el("div", "pc-table"); d.innerHTML = r.html; box.append(d); }
    (r.figures || []).forEach((f) => { const i = el("img", "pc-fig"); i.src = "data:image/png;base64," + f; i.alt = "Plot made by the code above"; box.append(i); });
    if (r.error) { const e = el("div", "pc-err"); e.append(el("code", "", r.error)); if (r.tip) e.append(el("p", "", r.tip)); box.append(e); }
  }

  // ---------- runnable examples: they share one memory, like a notebook ----------
  const cells = [];
  function makeCell(node) {
    const code = codeOf(node), wrap = el("div", "pc-cell"), bar = el("div", "pc-bar"), out = el("div", "pc-output");
    out.setAttribute("aria-live", "polite");
    const cell = { ran: false }, n = cells.push(cell);
    const run = () => {
      const note = el("span", "pc-wait"); out.replaceChildren(note);
      ask(() => {
        const before = cells.slice(0, n - 1).filter((c) => !c.ran); before.forEach((c) => { c.ran = true; }); cell.ran = true;
        return { type: "run", code: cm.getValue(), before: before.map((c) => c.cm.getValue()) };
      }, (t) => { note.textContent = t; }, (r) => { out.replaceChildren(); showOutput(out, r); if (!out.childNodes.length) out.append(el("span", "pc-wait", "Done. This code shows no output.")); });
    };
    shell(node).replaceWith(wrap);
    const host = el("div", "pc-editor"); wrap.append(host, bar, out);
    const cm = cell.cm = editor(host, code, "Example code, editable", run);
    bar.append(button("Run", "pc-run", run), button("Reset", "pc-quiet", () => { cm.setValue(code); out.replaceChildren(); }));
  }

  // ---------- exercises ----------
  const tasks = [];
  function makeExercise(box) {
    const id = box.id, level = box.dataset.level || "easy", title = box.getAttribute("title") || "Exercise";
    box.removeAttribute("title");
    const grab = (c) => { const n = box.querySelector("div.sourceCode:has(> pre." + c + "), pre." + c); const t = codeOf(n); if (n) shell(n).remove(); return t; };
    const starter = grab("starter"), tests = grab("tests"), setup = grab("setup");
    const head = el("div", "ex-head"), h = el("p", "ex-title", title), tag = el("span", "ex-level " + level, level[0].toUpperCase() + level.slice(1)), tick = el("span", "ex-tick");
    head.append(h, tag, tick); box.prepend(head);
    const hints = [...box.querySelectorAll(":scope > .hint")], sol = box.querySelector(":scope > .solution");
    const host = el("div", "pc-editor"), bar = el("div", "pc-bar"), out = el("div", "pc-output"), help = el("div", "ex-help");
    out.setAttribute("aria-live", "polite");
    const check = () => {
      const note = el("span", "pc-wait"); out.replaceChildren(note);
      ask(() => ({ type: "check", code: cm.getValue(), tests, setup }), (t) => { note.textContent = t; }, (r) => { out.replaceChildren(); verdict(r); });
    };
    if (setup) { const g = el("details", "ex-given"), s = el("summary", "", "Given: this code runs before yours"), pre = el("pre", "ex-tests"); pre.textContent = setup; g.append(s, pre); (hints[0] || sol).before(g); }
    (hints[0] || sol || box.lastChild).before(host, bar, out);
    const cm = editor(host, store.get("code:" + id, starter), "Your code for " + title, check);
    let save; cm.on("change", () => { clearTimeout(save); save = setTimeout(() => (cm.getValue() === starter ? store.del("code:" + id) : store.set("code:" + id, cm.getValue())), 400); });
    bar.append(button("Check my answer", "pc-run", check), button("Start again", "pc-quiet", () => { cm.setValue(starter); out.replaceChildren(); const s = store.get("solved", {}); delete s[id]; store.set("solved",s); paint(); }));

    function verdict(r) {
      showOutput(out, r);
      if (r.rows.length) {
        const good = r.rows.filter((x) => x.ok).length;
        const line = el("p", "ex-verdict " + (r.ok ? "good" : "bad"), r.ok ? `Correct. All ${good} tests passed.` : `${good} of ${r.rows.length} tests passed. Look at the first one marked ✗.`);
        const list = el("ul", "ex-rows");
        r.rows.forEach((x) => {
          const li = el("li", x.ok ? "good" : "bad"); li.append(el("span", "tm", x.ok ? "✓" : "✗"), el("code", "", x.label));
          if (!x.ok && x.expected !== "") { const d = el("dl"); d.append(el("dt", "", "expected"), el("dd", "", x.expected), el("dt", "", "yours"), el("dd", "", x.got)); li.append(d); }
          if (!x.ok && x.msg) li.append(el("p", "why", x.msg));
          list.append(li);
        });
        out.prepend(line); line.after(list);
      }
      if (r.ok) { const s = store.get("solved", {}); s[id] = page; store.set("solved", s); }
      paint();
    }
    const fold = (node, label) => { const d = el("details", "ex-fold"), s = el("summary", "", label); d.append(s); while (node.firstChild) d.append(node.firstChild); node.remove(); help.append(d); };
    hints.forEach((n, i) => fold(n, hints.length > 1 ? `Hint ${i + 1}` : "Hint"));
    if (tests) { const p = el("pre", "ex-tests"), w = el("div"); p.textContent = tests; w.append(p); box.append(w); fold(w, "See the tests"); }
    if (sol) fold(sol, "Solution and the thinking behind it");
    box.append(help);
    tasks.push({ id, tick, box });
  }

  // ---------- progress ----------
  let meter = null;
  function paint() {
    const s = store.get("solved", {}); let n = 0;
    tasks.forEach((t) => { const ok = t.id in s; n += ok; t.tick.textContent = ok ? "✓ Solved" : ""; t.box.classList.toggle("solved", ok); });
    if (meter) { meter.bar.value = n; meter.text.textContent = `${n} of ${tasks.length} exercises on this page solved`; }
  }
  async function progressPage(host) {
    const s = store.get("solved", {}), list = await (await fetch(new URL("manifest.json", base))).json();
    const total = list.reduce((a, p) => a + p.ids.length, 0), done = list.reduce((a, p) => a + p.ids.filter((i) => i in s).length, 0);
    host.append(el("p", "lead", `You have solved ${done} of ${total} tasks.`));
    const t = el("table", "table progress-table"), b = el("tbody"), hr = el("tr"); ["Page", "Solved", ""].forEach((x) => hr.append(el("th", "", x)));
    const th = el("thead"); th.append(hr); t.append(th, b);
    list.forEach((p) => {
      const n = p.ids.filter((i) => i in s).length, r = el("tr"), a = el("a", "", p.title), m = el("progress"); a.href = p.page; m.max = p.ids.length; m.value = n; m.setAttribute("aria-label", p.title);
      const c1 = el("td"), c3 = el("td"); c1.append(a); c3.append(m); r.append(c1, el("td", "", `${n} / ${p.ids.length}`), c3); b.append(r);
    });
    host.append(t);
    const keep = button("Download my progress", "pc-quiet", () => {
      const all = {}; Object.keys(localStorage).filter((k) => k.startsWith("pyabg:")).forEach((k) => { all[k] = localStorage.getItem(k); });
      const a = el("a"); a.href = URL.createObjectURL(new Blob([JSON.stringify(all)], { type: "application/json" })); a.download = "python-course-progress.json"; a.click(); URL.revokeObjectURL(a.href);
    });
    const file = el("input"); file.type = "file"; file.accept = ".json"; file.id = "restore";
    const lab = el("label", "", "Restore progress from a file "); lab.htmlFor = "restore";
    file.addEventListener("change", async () => {
      try { Object.entries(JSON.parse(await file.files[0].text())).forEach(([k, v]) => { if (k.startsWith("pyabg:")) localStorage.setItem(k, v); }); location.reload(); }
      catch { lab.textContent = "That file could not be read. Choose the file this page downloaded. "; }
    });
    const row = el("div", "pc-bar"); row.append(keep, lab, file); host.append(row);
  }

  function makeStudyDemo(panel) {
    const states = [...panel.querySelectorAll(".study-state")];
    const options = el("div", "study-options");
    const display = panel.querySelector(".study-display");
    const controls = states.map((state, index) => {
      const title = state.querySelector("h5");
      const control = button(title.textContent, "study-choice", () => select(index));
      title.hidden = true;
      options.append(control);
      return control;
    });
    function select(index) {
      states.forEach((state, i) => {
        state.hidden = i !== index;
        controls[i].setAttribute("aria-pressed", String(i === index));
      });
    }
    display.before(options);
    select(0);
    display.setAttribute("aria-live", "polite");
  }

  function init() {
    document.querySelectorAll(".study-demo").forEach(makeStudyDemo);
    document.querySelectorAll(".exercise").forEach(makeExercise);
    document.querySelectorAll("div.sourceCode:has(> pre.run)").forEach(makeCell);
    const host = document.getElementById("my-progress"); if (host) progressPage(host);
    if (tasks.length) {
      const m = el("div", "page-meter"), bar = el("progress"), text = el("span"); bar.max = tasks.length; bar.setAttribute("aria-label", "Exercises solved on this page"); m.append(bar, text);
      document.querySelector("#title-block-header")?.after(m); meter = { bar, text }; paint();
    }
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
