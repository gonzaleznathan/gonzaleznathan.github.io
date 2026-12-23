#!/usr/bin/env python3
"""Check the built site: python3 src/check.py [--external]"""

import json
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://gonzaleznathan.github.io"
VOID = {"area", "base", "br", "col", "hr", "img", "input", "link", "meta", "source", "wbr"}


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.links, self.images, self.headings, self.stack, self.errors = [], [], [], [], [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        self.links += [a[k] for k in ("href", "src") if a.get(k)]
        if a.get("property") == "og:image":
            self.links.append(a["content"])
        if tag == "img":
            self.images.append(a)
        if re.fullmatch("h[1-6]", tag):
            self.headings.append(int(tag[1]))
        if tag not in VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if not self.stack or self.stack.pop() != tag:
            self.errors.append(f"mismatched </{tag}> on line {self.getpos()[0]}")


files = [p for p in ROOT.rglob("*.html") if ".git" not in p.parts]
pages, problems, external = {}, [], set()
for f in files:
    parser = Page()
    parser.feed(f.read_text(encoding="utf-8"))
    pages[f] = parser

for f, p in pages.items():
    name, text = f.relative_to(ROOT), f.read_text(encoding="utf-8")
    problems += [f"{name}: {e}" for e in p.errors]
    if p.stack:
        problems.append(f"{name}: unclosed {p.stack}")
    if len(p.ids) != len(set(p.ids)):
        problems.append(f"{name}: duplicate id")
    if p.headings.count(1) != 1:
        problems.append(f"{name}: needs exactly one h1")
    problems += [f"{name}: heading jumps from h{a} to h{b}" for a, b in zip(p.headings, p.headings[1:]) if b > a + 1]
    problems += [f"{name}: image without alt or size: {i.get('src')}" for i in p.images if not {"alt", "width", "height"} <= i.keys()]
    description = re.search(r'name="description" content="([^"]+)"', text)
    if not description or not 20 <= len(description[1]) <= 200:
        problems.append(f"{name}: description missing or wrong length")
    for block in re.findall(r"ld\+json\">(.*?)</script>", text):
        json.loads(block)
    if re.search(r"untitled|lorem|TODO", text, re.I):
        problems.append(f"{name}: leftover placeholder text")
    for url in p.links:
        if url.startswith(SITE):
            url = url[len(SITE):] or "/"
        if url.startswith("http"):
            external.add(url)
            continue
        if url.startswith("mailto:"):
            continue
        path, _, anchor = url.partition("#")
        target = ROOT / unquote(path).lstrip("/") if path else f
        if target.is_dir():
            target /= "index.html"
        if not target.exists():
            problems.append(f"{name}: broken link {url}")
        elif anchor and anchor not in pages[target].ids:
            problems.append(f"{name}: missing anchor {url}")

shown = "".join(f.read_text(encoding="utf-8") for f in files)
for f in (ROOT / "src/data/projects").glob("*.json"):
    project = json.loads(f.read_text(encoding="utf-8"))
    if project["status"] != "published" and project["title"] in shown:
        problems.append(f"draft project is visible: {project['title']}")


def status(url):
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        return url, urllib.request.urlopen(request, timeout=20).status
    except Exception as error:  # report every kind of failure
        return url, getattr(error, "code", error)


if "--external" in sys.argv:
    with ThreadPoolExecutor(8) as pool:
        for url, code in pool.map(status, sorted(external)):
            print(code, url)

print("\n".join(problems) or f"OK: {len(files)} pages, {len(external)} external links")
sys.exit(bool(problems))
