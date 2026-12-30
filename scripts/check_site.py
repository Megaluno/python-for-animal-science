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
        if 'study-demo' in cls:
            self.illustrations += 1
        if 'study-state' in cls:
            self.scenarios += 1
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
    parser.illustrations = parser.scenarios = 0
    parser.feed(filename.read_text(encoding='utf-8'))
    number = filename.name[:2]
    if number.isdigit() and 18 <= int(number) <= 45 and 'practice' not in filename.name:
        required = {f'learn-{number}-{level}' for level in 'emh'}
        if not required.issubset(parser.tasks) or parser.illustrations < 1 or parser.scenarios < 3:
            errors.append((filename.name, 'incomplete worked comparison or assessment sequence'))
    if parser.tasks != expected.pop(filename.name,set()) or len(parser.tasks) != parser.tests:
        errors.append((filename.name,'missing exercise or checker'))
assert not expected, list(expected)
assert not errors, errors[:20]
print(len(pages), 'exercise pages checked')
