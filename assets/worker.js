// Runs Python (Pyodide) away from the page, so a stuck loop never freezes the browser.
const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.29.3/full/";
const root = new URL("../", self.location.href);
let py = null, H = null, pageNS = null;

async function boot() {
  importScripts(PYODIDE + "pyodide.js");
  py = await loadPyodide({ indexURL: PYODIDE, env: { MPLBACKEND: "Agg", HOME: "/home/pyodide" } });
  py.FS.mkdirTree("data");
  const files = await (await fetch(new URL("data/files.json", root))).json();
  await Promise.all(files.map(async (f) => {
    const r = await fetch(new URL("data/" + f, root));
    py.FS.writeFile("data/" + f, new Uint8Array(await r.arrayBuffer()));
  }));
  const code = await (await fetch(new URL("assets/harness.py", root))).text();
  py.FS.writeFile("harness.py", code);
  H = py.pyimport("harness");
  pageNS = py.runPython("{'__name__': '__main__'}");
}
const ready = boot().then(() => postMessage({ type: "ready" }),
  (e) => postMessage({ type: "fatal", message: String(e) }));

async function packages(code) {
  if (/^\s*(import|from)\s/m.test(code)) {
    postMessage({ type: "status", text: "Loading libraries…" });
    await py.loadPackagesFromImports(code);
    if (/\bnetworkx\b/.test(code)) await py.loadPackage("scipy"); // some NetworkX functions need it
    const extra = ["seaborn", "plotly"].filter((m) => new RegExp("^\\s*(import|from)\\s+" + m, "m").test(code));
    if (extra.length) {
      await py.loadPackage(["micropip", "pandas", "matplotlib"]);
      await py.pyimport("micropip").install(extra);
    }
  }
}
const toJS = (p) => { const o = p.toJs({ dict_converter: Object.fromEntries }); p.destroy(); return o; };

self.onmessage = async ({ data: m }) => {
  await ready;
  if (!H) return;
  try {
    let result;
    if (m.type === "run") {
      const all = [...(m.before || []), m.code];
      await packages(all.join("\n"));
      postMessage({ type: "started", id: m.id });
      for (const c of m.before || []) { H.run_cell(c, pageNS).destroy(); H.take_figures().destroy(); }
      result = toJS(H.run_cell(m.code, pageNS));
    } else {
      await packages([m.setup, m.code, m.tests].join("\n"));
      postMessage({ type: "started", id: m.id });
      result = toJS(H.run_exercise(m.code, m.tests, m.setup));
    }
    result.figures = toJS(H.take_figures());
    postMessage({ type: "result", id: m.id, result });
  } catch (e) {
    postMessage({ type: "result", id: m.id, result: { rows: [], stdout: "", ok: false, figures: [], error: String(e.message || e).split("\n").slice(-3).join(" "), tip: "" } });
  }
};
