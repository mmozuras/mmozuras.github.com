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
        self.path = path
        self.errors = []
        self.ids = set()
        self.tags = []
        self.main_navs = 0
        self.heading_level = 0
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
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            level = int(tag[1])
            if level > self.heading_level + 1:
                self.errors.append(f"{self.path}: skipped heading level before {tag}")
            self.heading_level = level
        if tag == "source" and "srcset" in attrs:
            for candidate in attrs["srcset"].split(","):
                self.links.append(candidate.strip().split()[0])
        if "id" in attrs:
            if attrs["id"] in self.ids:
                self.errors.append(f"{self.path}: duplicate id {attrs['id']}")
            self.ids.add(attrs["id"])
        if tag == "img" and "alt" not in attrs:
            self.errors.append(f"{self.path}: missing image alt attribute")
        if tag == "meta" and attrs.get("property") == "og:image":
            self.links.append(attrs["content"])
        if tag == "link" and attrs.get("rel") == "canonical":
            self.canonicals.append(attrs["href"])
        if tag == "meta" and attrs.get("http-equiv") == "refresh":
            self.redirect = True
        if tag == "nav" and attrs.get("aria-label") == "Main":
            self.main_navs += 1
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


feed = ElementTree.parse(root / "atom.xml")
entries = feed.findall("{http://www.w3.org/2005/Atom}entry")
if not entries:
    errors.append("Empty Atom feed")
sitemap = ElementTree.parse(root / "sitemap.xml")
locations = {url.text for url in sitemap.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")}
if not locations or "https://codingfearlessly.com/404.html" in locations:
    errors.append("Empty sitemap or indexed 404 page")

for path in root.rglob("*.html"):
    if path.is_relative_to(root / "static"):
        continue
    page = Page(path)
    errors.extend(page.errors)
    if not page.redirect:
        if page.main_navs != 1:
            errors.append(f"{path}: expected one main navigation")
        for tag in ("main", "h1"):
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

archive = Page(root / "writing.html").entries
home = Page(root / "index.html")
if not archive or home.entries[:5] != archive[:5]:
    errors.append("Recent writing must match the latest archive entries")
if "/writing" not in home.links or not set(home.entries).issubset(archive):
    errors.append("Check homepage links against the writing archive")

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
    old_archive = previous / "writing.html"
    if not old_archive.exists():
        old_archive = previous / "index.html"
    if Page(old_archive).entries != archive:
        errors.append("Archive article links changed")

print(len(archive), "archive entries")
if errors:
    sys.exit("\n".join(errors))
