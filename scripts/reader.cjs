// Run after quarto render. No npm dependencies are required.
const fs = require('node:fs');
const path = require('node:path');
const base = path.resolve(__dirname, '..');
const get = f => fs.readFileSync(path.join(base,f),'utf8');
const readJSON = f => JSON.parse(get(f));
const quote = value => JSON.stringify(value).replaceAll('<','\\u003c');
const escapeText = text => text.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
const manifest = readJSON('assets/manifest.json');
const labels = {
  'index.html': 'Start here', 'progress.html': 'My progress', 'data.html': 'Practice data',
  'roadmap.html': 'Course map',
  ...Object.fromEntries(manifest.map(p=>[p.page,p.page.slice(0,2)+'  '+p.title])),
  'glossary.html': 'Glossary', 'resources.html': 'Sources'
};
const pages = {};
for (const name of Object.keys(labels)) {
  const match = get('docs/'+name).match(/<main\b[^>]*>([\s\S]*?)<\/main>/);
  if (!match) throw Error('Missing book content in '+name);
  pages[name] = match[1];
}
for (const page of manifest) {
  for (const id of page.ids) {
    if (!pages[page.page].includes('id="'+id+'"')) throw Error('Missing exercise '+id);
  }
}

// Embed the same local dataset, harness and worker used on the hosted site.
const data = Object.fromEntries(readJSON('data/files.json').map(f=>[f,get('data/'+f)]));
const worker = get('assets/worker.js')
  .replace(/const root = .*?;/,'')
  .replace(/const files = [\s\S]*?py.FS.writeFile\("harness.py", code\);/,() =>
    'const files='+quote(data)+';for(const f in files)py.FS.writeFile("data/"+f,files[f]);'+
    'py.FS.writeFile("harness.py",'+quote(get('assets/harness.py'))+');');
const js = get('assets/course.js')
  .replace(/const base = .*?;/,'')
  .replace(/const page = .*?;/,'const page = current;')
  .replace('new URL("worker.js", base)','URL.createObjectURL(new Blob([workerScript],{type:"text/javascript"}))')
  .replace('await (await fetch(new URL("manifest.json", base))).json()','manifest')
  .replace('a.href = p.page;', 'a.href = "?lesson="+p.page;');
if (js.includes('new URL(') || worker.includes('new URL(')) throw Error('Reader paths need updating');
const downloads = Object.fromEntries(fs.readdirSync(path.join(base,'downloads')).map(name=>[
  name, fs.readFileSync(path.join(base,'downloads',name)).toString('base64')
]));
const nav = Object.entries(labels).map(([k,v])=>'<a href="?lesson='+k+'">'+escapeText(v)+'</a>').join('');
const app = 'const pages='+quote(pages)+',manifest='+quote(manifest)+',workerScript='+quote(worker)+
  ',downloads='+quote(downloads)+',labels='+quote(labels)+';'+get('scripts/reader.js');
const css = get('assets/codemirror.css')+get('custom.scss').split('/*-- scss:rules --*/')[1]+
  get('assets/field.css')+get('scripts/reader.css');
const scripts = [app,...['codemirror.js','cm-python.js','cm-brackets.js'].map(f=>get('assets/'+f)),js]
  .map(source=>'<script>'+source.replace(/<\/script/gi,'<\\/script')+'</script>').join('\n');
const doc = `<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Python for Animal Science</title><style>${css}</style>
<aside><a class="brand" href="?lesson=index.html">Python for Animal Science</a>
<input type="search" aria-label="Filter chapters" placeholder="Find a chapter"><nav>${nav}</nav></aside>
<main></main>${scripts}
<script async src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-chtml.js"></script></html>`;
fs.writeFileSync(path.resolve(base,'docs','reader.html'),doc);
console.log(Object.keys(pages).length,'pages packed in docs/reader.html');
