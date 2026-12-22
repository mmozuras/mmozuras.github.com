"""Check rendered blog pages and optionally compare them with a previous build."""
from html.parser import HTMLParser
from pathlib import Path
import sys
from urllib.parse import unquote, urljoin, urlsplit
from xml.etree import ElementTree

root = Path("_site")
errors = []


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.tags = []
        self.in_header = False
        self.redirect = False
        self.entries = []
        self.links = []
        self.canonicals = []
        self.feed(path.read_text())
        self.close()

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        attrs = dict(attrs)
        if tag == "link" and attrs.get("rel") == "canonical":
            self.canonicals.append(attrs["href"])
        if tag == "meta" and attrs.get("http-equiv") == "refresh":
            self.redirect = True
        if tag == "header":
            self.in_header = True
        if tag == "a" and self.in_header and "article" in self.tags:
            self.entries.append(attrs["href"])
        for attr in ("href", "src"):
            if attr in attrs:
                self.links.append(attrs[attr])

    def handle_endtag(self, tag):
        if tag == "header":
            self.in_header = False


for name in ("atom.xml", "sitemap.xml"):
    ElementTree.parse(root / name)

for path in root.rglob("*.html"):
    page = Page(path)
    if path.is_relative_to(root / "static"):
        continue
    if not page.redirect:
        for tag in ("main", "h1", "nav"):
            if page.tags.count(tag) != 1:
                errors.append(f"{path}: expected one {tag}")
    if len(page.canonicals) != 1 or not page.canonicals[0].startswith("https://"):
        errors.append(f"{path}: invalid canonical")
    for href in page.links:
        url = urlsplit(urljoin("https://codingfearlessly.com/" + str(path.relative_to(root)), href))
        if url.hostname != "codingfearlessly.com":
            continue
        target = root / unquote(url.path).lstrip("/")
        if not any(p.is_file() for p in (target, Path(str(target) + ".html"), target / "index.html")):
            errors.append(f"{path}: missing {href}")

if len(sys.argv) > 1:
    previous = Path(sys.argv[1])
    if not (previous / "index.html").is_file():
        sys.exit("Missing previous build")
    for path in previous.rglob("*.html"):
        current = root / path.relative_to(previous)
        if not current.is_file():
            errors.append(f"Lost page: {path}")
        elif Page(path).redirect and Page(current).canonicals != [
            url.replace("http://", "https://", 1) for url in Page(path).canonicals
        ]:
            errors.append(f"Redirect changed: {path}")
    if Page(previous / "index.html").entries != Page(root / "index.html").entries:
        errors.append("Homepage article links changed")

print(len(Page(root / "index.html").entries), "homepage entries")
if errors:
    sys.exit("\n".join(errors))
