"""Check the rendered book, including every exercise and local navigation link."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
import json

root = Path(__file__).resolve().parents[1] / 'docs'
pages = json.loads((root / 'assets/manifest.json').read_text(encoding='utf-8'))
expected = {p['page']: set(p['ids']) for p in pages}
errors = []

class Page(HTMLParser):
    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        cls = (d.get('class') or '').split()
        if 'exercise' in cls:
            self.tasks.add(d.get('id'))
            if 'quarto-float' in cls:
                errors.append((filename.name, d.get('id'), 'exercise rendered as a float, hiding its hint and solution controls'))
        if tag == 'pre' and 'tests' in cls:
            self.tests += 1
        link = d.get('href' if tag == 'a' else 'src')
        if not link:
            return
        u = urlsplit(link)
        if not u.scheme and not u.netloc and u.path and not (root / unquote(u.path)).exists():
            errors.append((filename.name,link))

for filename in root.glob('*.html'):
    parser = Page()
    parser.tasks, parser.tests = set(), 0
    parser.feed(filename.read_text(encoding='utf-8'))
    if parser.tasks != expected.pop(filename.name,set()) or len(parser.tasks) != parser.tests:
        errors.append((filename.name,'missing exercise or checker'))
assert not expected, list(expected)
assert not errors, errors[:20]
print(len(pages), 'exercise pages checked')
