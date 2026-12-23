#!/usr/bin/env python3
"""Build the site: python3 src/build.py

Reads src/data, src/archive and src/abstract.md, and writes plain HTML pages to the repository root for GitHub Pages.
Only the Python standard library is needed. Edit the data files, not the generated HTML.
"""

import json
import re
from html import escape
from pathlib import Path

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
RESUME = "assets/nathan-gonzalez-resume.pdf"  # add this file and résumé links appear everywhere
PORTRAIT = "assets/img/portrait.webp"  # add this file and it replaces the monogram
ARCHIVE_REPO = "https://github.com/gonzaleznathan/Portfolio"
NAV = [("Home", "/"), ("About", "/about/"), ("Experience", "/experience/"), ("Projects", "/projects/"),
       ("Research", "/research/"), ("Education", "/education/"), ("Contact", "/contact/")]
REQUIRED = ["slug", "title", "summary", "image", "repo", "demo", "description", "screenshots", "architecture",
            "technologies", "methodology", "evaluation", "limitations", "future"]


def load(name):
    return json.loads((SRC / "data" / name).read_text(encoding="utf-8"))


SITE = load("site.json")
PAGES = []


# ---------- text ----------

def inline(text):
    text = escape(text, quote=False)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+|/[^)\s]*)\)", r'<a href="\2">\1</a>', text)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)


def paragraphs(items):
    return "".join(f"<p>{inline(p)}</p>" for p in items)


def bullets(items):
    return "<ul>" + "".join(f"<li>{inline(i)}</li>" for i in items) + "</ul>"


def table(rows):
    head = "".join(f'<th scope="col">{inline(c)}</th>' for c in rows[0])
    body = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in row) + "</tr>" for row in rows[1:])
    return (f'<div class="table" tabindex="0" role="region" aria-label="Table, scrolls sideways if wide"><table>'
            f"<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>")


ITEM = re.compile(r"^(\s*)(-|\d+\.)\s+(.*)$")


def list_html(lines):
    """Nested lists, by indentation."""
    base = len(ITEM.match(lines[0])[1])
    tag = "ul" if ITEM.match(lines[0])[2] == "-" else "ol"
    out, i = [], 0
    while i < len(lines):
        text = ITEM.match(lines[i])[3]
        j = i + 1
        while j < len(lines) and len(ITEM.match(lines[j])[1]) > base:
            j += 1
        out.append(f"<li>{inline(text)}{list_html(lines[i + 1:j]) if j > i + 1 else ''}</li>")
        i = j
    return f"<{tag}>{''.join(out)}</{tag}>"


def markdown(text):
    """The small part of Markdown the archive uses. The first heading is dropped: the page has its own."""
    lines, out, i = text.splitlines(), [], 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
        elif line.startswith("#"):
            level = len(line) - len(line.lstrip("#"))
            if level > 1:
                out.append(f"<h{level}>{inline(line[level:].strip())}</h{level}>")
            i += 1
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            out.append(table([rows[0]] + rows[2:]))
        elif ITEM.match(line):
            block = []
            while i < len(lines) and (ITEM.match(lines[i]) or (
                    not lines[i].strip() and i + 1 < len(lines) and ITEM.match(lines[i + 1]))):
                if lines[i].strip():
                    block.append(lines[i])
                i += 1
            out.append(list_html(block))
        else:
            block = []
            while i < len(lines) and lines[i].strip() and not lines[i].startswith(("#", "|")) and not ITEM.match(lines[i]):
                block.append(lines[i].strip())
                i += 1
            out.append(f"<p>{inline(' '.join(block))}</p>")
    return "".join(out)


# ---------- components ----------

def link(pair):
    return f'<a href="{pair[1]}">{escape(pair[0])}</a>'


def more_link(item):
    return f"<p>{link(item['link'])}</p>" if "link" in item else ""


def button(text, href, primary=False):
    return f'<li><a class="button{" primary" if primary else ""}" href="{href}">{escape(text)}</a></li>'


def profile_links():
    links = [("Résumé", "/" + RESUME)] if (ROOT / RESUME).exists() else []
    links += [("LinkedIn", SITE["linkedin"]), ("GitHub", SITE["github"])]
    return links + ([("Email", "mailto:" + SITE["email"])] if SITE["email"] else [])


def picture(name, alt, eager=False):
    path = f"assets/img/{name}.webp"
    width, height = webp_size(ROOT / path)
    loading = ' fetchpriority="high"' if eager else ' loading="lazy" decoding="async"'
    return f'<img src="/{path}" width="{width}" height="{height}" alt="{escape(alt)}"{loading}>'


def webp_size(path):
    data = path.read_bytes()
    if data[12:16] == b"VP8 ":
        return int.from_bytes(data[26:28], "little") & 0x3FFF, int.from_bytes(data[28:30], "little") & 0x3FFF
    if data[12:16] == b"VP8X":
        return int.from_bytes(data[24:27], "little") + 1, int.from_bytes(data[27:30], "little") + 1
    bits = int.from_bytes(data[21:25], "little")  # lossless
    return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1


def flow(steps):
    return '<ol class="flow">' + "".join(f"<li>{escape(s)}</li>" for s in steps) + "</ol>"


def interval(d):
    def at(value):
        return f"{(value - d['min']) / (d['max'] - d['min']) * 100:.2f}%"

    ticks = "".join(f'<span class="tick" style="left:{at(t)}">{t}</span>' for t in d["ticks"])
    width = (d["high"] - d["low"]) / (d["max"] - d["min"]) * 100
    return f"""<figure class="interval"><figcaption>{escape(d['caption'])}</figcaption>
<div class="plot" role="img" aria-label="Difference {d['mid']} points, 95% interval {d['low']} to {d['high']}">
<span class="zero" style="left:{at(0)}"></span><span class="range" style="left:{at(d['low'])};width:{width:.2f}%"></span>
<span class="dot" style="left:{at(d['mid'])}"></span>{ticks}</div><p class="note">{escape(d['note'])}</p></figure>"""


def feature(p):
    href = f"/projects/{p['slug']}/"
    figure = interval(p["evaluation"]["interval"]) if "interval" in p["evaluation"] else ""
    return f"""<article class="feature"><a href="{href}" tabindex="-1" aria-hidden="true">{picture(p['image']['file'], '')}</a>
<div class="body"><h3><a href="{href}">{escape(p['title'])}</a></h3><p>{escape(p['summary'])}</p>{figure}
<ul class="actions">{button('Read the case study', href, True)}{button('Live demo', p['demo'])}{button('Code', p['repo'])}</ul></div></article>"""


def archive_card(p):
    return f"""<li class="card">{picture(p['image'], p['alt'])}<div class="body"><h3><a href="/projects/{p['slug']}/">{escape(p['title'])}</a></h3>
<p>{escape(p['summary'])}</p><p class="tools">{escape(p['tools'])}</p></div></li>"""


def section(title, body, more=None, ident=""):
    extra = link(more) if more else ""
    anchor = f' id="{ident}"' if ident else ""
    return f'<section class="section"{anchor}><div class="wrap"><div class="section-head"><h2>{escape(title)}</h2>{extra}</div>{body}</div></section>'


def head(title, lede="", crumb=None):
    back = f'<a class="crumb" href="{crumb[1]}">&larr; {escape(crumb[0])}</a>' if crumb else ""
    return f'<div class="wrap page-head">{back}<h1>{escape(title)}</h1>{f"<p>{inline(lede)}</p>" if lede else ""}</div>'


def page(path, title, description, body, data=None, listed=True):
    url = SITE["url"] + path
    top = "/" + path.strip("/").split("/")[0] + "/" if path != "/" else "/"
    nav = "".join(
        f'<li><a href="{href}"{current(href, path, top)}>{name}</a></li>' for name, href in NAV)
    if (ROOT / RESUME).exists():
        nav += f'<li><a href="/{RESUME}">Résumé</a></li>'
    schema = f'<script type="application/ld+json">{json.dumps(data, ensure_ascii=False)}</script>' if data else ""
    footer = "".join(f"<li>{link(pair)}</li>" for pair in profile_links())
    image = SITE["url"] + "/assets/og-image.png"
    canonical = f'<link rel="canonical" href="{url}">' if listed else '<meta name="robots" content="noindex">'
    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title>
<meta name="description" content="{escape(description)}">
{canonical}
<meta property="og:type" content="website">
<meta property="og:site_name" content="{SITE['display_name']}">
<meta property="og:title" content="{escape(title)}">
<meta property="og:description" content="{escape(description)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{image}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{SITE['display_name']}, {SITE['title']}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0C1017">
<link rel="icon" href="/favicon.ico" sizes="32x32">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<link rel="preload" href="/assets/fonts/inter-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/site.css">
<script>document.documentElement.classList.add("js")</script>
<script src="/assets/site.js" defer></script>
{schema}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="site-header"><div class="wrap">
<a class="brand" href="/">{SITE['name']}</a>
<button class="menu" type="button" aria-expanded="false" aria-controls="site-nav">Menu</button>
<nav id="site-nav" aria-label="Main"><ul class="nav">{nav}</ul></nav>
</div></header>
<main id="main">{body}</main>
<footer class="site-footer"><div class="wrap"><p>&copy; {SITE['year']} {SITE['name']}</p><ul>{footer}</ul></div></footer>
</body>
</html>
"""
    target = ROOT / (path.strip("/") + "/index.html" if path.endswith("/") else path.strip("/"))
    if path == "/":
        target = ROOT / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(html, encoding="utf-8")
    if listed:
        PAGES.append(url)


def current(href, path, top):
    if href == path:
        return ' aria-current="page"'
    return ' aria-current="true"' if href != "/" and href == top else ""


# ---------- pages ----------

def experience_rows(jobs):
    rows = []
    for job in jobs:
        note = f"<p>{escape(job['note'])}</p>" if "note" in job else ""
        rows.append(f"""<li id="{job['id']}"><div><h2>{escape(job['title'])}</h2><p>{escape(job['organization'])}</p><p class="small">{escape(job['dates'])}<br>{escape(job['location'])}</p>{note}</div>
<div class="prose">{bullets(job['details'])}{more_link(job)}</div></li>""")
    return f'<ul class="rows jobs">{"".join(rows)}</ul>'


def experience_highlights(jobs):
    return '<ul class="rows">' + "".join(
        f"<li><h3>{escape(j['title'])}</h3><div><p class=\"employer\">{escape(j['organization'])}, {escape(j['dates'])}</p><p>{escape(j['highlight'])}</p></div></li>"
        for j in jobs if "highlight" in j) + "</ul>"


def expertise_rows(items):
    return '<ul class="rows">' + "".join(
        f"<li><h3>{escape(i['area'])}</h3><div><p>{escape(i['skills'])}</p><p class=\"small\">Seen in {link(i['seen_in'])}</p></div></li>"
        for i in items) + "</ul>"


def published_projects():
    projects = [json.loads(f.read_text(encoding="utf-8")) for f in sorted((SRC / "data/projects").glob("*.json"))]
    ready = [p for p in projects if p["status"] == "published"]
    for p in ready:
        missing = [key for key in REQUIRED if not p.get(key)]
        if missing:
            raise SystemExit(f"{p['title']} is marked published but is missing: {', '.join(missing)}")
    return ready


def project_page(p):
    shots = "".join(f"<figure>{picture(s['file'], s['alt'])}<figcaption>{escape(s['caption'])}</figcaption></figure>"
                    for s in p["screenshots"])
    ev = p["evaluation"]
    figure = interval(ev["interval"]) if "interval" in ev else ""
    credit = p["image"].get("credit")
    notes = [p["note"]] if p.get("note") else []
    if credit:
        notes.append(f"Cover image by [{credit[0]}]({credit[1]}).")
    body = head(p["title"], p["summary"], ("Projects", "/projects/")) + f"""<div class="wrap" style="padding-bottom:var(--gap)">
<div class="prose">{paragraphs(p['description'])}
<ul class="actions">{button('Open the live demo', p['demo'], True)}{button('View the code', p['repo'])}</ul>
<h2>Evaluation results</h2>{paragraphs(ev['text'])}{table(ev['table'])}{figure}
<h2>Methodology</h2>{bullets(p['methodology'])}
<h2>Architecture</h2>{flow(p['architecture']['flow'])}{paragraphs(p['architecture']['text'])}
<h2>Technologies</h2><p>{escape(', '.join(p['technologies']))}</p>
<h2>Screenshots</h2><div class="shots">{shots}</div>
<h2>Limitations</h2>{bullets(p['limitations'])}
<h2>Future improvements</h2>{bullets(p['future'])}
<p class="small muted">{inline(' '.join(notes))}</p></div></div>"""
    page(f"/projects/{p['slug']}/", f"{p['title']} | {SITE['name']}", p["summary"], body)


def archive_page(p):
    text = (SRC / "archive" / f"{p['slug']}.md").read_text(encoding="utf-8")
    body = head(p["title"], p["summary"], ("Academic Project Archive", "/projects/#archive")) + f"""<div class="wrap" style="padding-bottom:var(--gap)">
{picture(p['image'], p['alt'], True).replace('<img', '<img class="banner"')}
<div class="prose">{markdown(text)}<ul class="actions">{button('View the code', f"{ARCHIVE_REPO}/tree/main/{p['repo']}")}</ul></div></div>"""
    page(f"/projects/{p['slug']}/", f"{p['title']} | {SITE['name']}", p["summary"], body)


def study(s, record):
    extra = "<h3>Methods and evaluation</h3>" + bullets(s["methods"]) if s["methods"] else ""
    for f in s["figures"]:
        extra += f"<figure>{picture(f['file'], f['alt'])}<figcaption>{escape(f['caption'])}</figcaption></figure>"
    if s["results"]:
        extra += "<h3>Results</h3>" + bullets(s["results"])
    return f"""<section class="section" id="{s['id']}"><div class="wrap"><div class="prose"><h2>{escape(s['name'])}</h2><p class="muted">{escape(s['question'])}</p>
{paragraphs(s['body'])}<h3>How it works</h3>{flow(s['flow'])}<p class="flow-note">Simplified diagram based on the dissertation abstract. Full methods and results are in the <a href="{record}">dissertation</a>.</p>{extra}</div></div></section>"""


def build():
    projects, archive = published_projects(), load("archive.json")
    experience, expertise, research = load("experience.json"), load("expertise.json"), load("research.json")
    about, education = load("about.json"), load("education.json")
    links = profile_links()
    portrait = "portrait" if (ROOT / PORTRAIT).exists() else "monogram"
    alt = "Portrait of Nathan Gonzalez" if portrait == "portrait" else "Nathan Gonzalez monogram"
    contact = f'<ul class="actions" style="margin-top:0">{"".join(button(n, h, i == 0) for i, (n, h) in enumerate(links))}</ul>'

    person = {"@context": "https://schema.org", "@type": "Person", "name": SITE["name"], "honorificSuffix": "Ph.D.",
              "jobTitle": SITE["title"], "worksFor": {"@type": "Organization", "name": SITE["employer"]}, "url": SITE["url"] + "/", "sameAs": [SITE["github"], SITE["linkedin"]],
              "alumniOf": {"@type": "CollegeOrUniversity", "name": "University of Central Florida"},
              "knowsAbout": [e["area"] for e in expertise]}
    studies = "".join(f'<li><h3><a href="/research/#{s["id"]}">{escape(s["name"])}</a></h3><p>{escape(s["question"])}</p></li>'
                      for s in research["studies"])
    page("/", f"{SITE['display_name']} | {SITE['title']}",
         f"{SITE['title']} in {SITE['fields'].replace('&', 'and')}. {SITE['intro']}",
         f"""<div class="wrap hero"><div><h1>{SITE['display_name']}</h1><p class="role">{SITE['title']}</p><p class="fields">{escape(SITE['fields'])}</p>
<p class="lede">{escape(SITE['intro'])}</p><ul class="actions">{button('View projects', '/projects/', True)}{''.join(button(n, h) for n, h in links)}</ul></div>
<figure class="portrait">{picture(portrait, alt, True)}<figcaption>{SITE['motto']}</figcaption></figure></div>"""
         + section("Featured projects" if len(projects) > 1 else "Featured project", "".join(map(feature, projects)), ("All projects", "/projects/"))
         + section("Professional experience", experience_highlights(experience), ("More on experience", "/experience/"))
         + section("Research", f'<ul class="rows">{studies}</ul>', ("Read about the research", "/research/"))
         + section("Technical expertise", expertise_rows(expertise))
         + section("Contact", contact), person)

    page("/about/", f"About | {SITE['name']}", "Data Scientist with doctoral training in language models, networks and statistical methods.",
         head("About") + f"""<div class="wrap prose" style="margin-inline:auto;max-width:70rem;padding-bottom:var(--gap)"><div class="prose">{paragraphs(about['paragraphs'])}
<blockquote>{SITE['motto']}</blockquote></div></div>"""
         + section("Research interests", '<ul class="rows">' + "".join(f"<li><h3>{escape(a)}</h3><p>{escape(b)}</p></li>" for a, b in about["interests"]) + "</ul>")
         + section("Technical expertise", expertise_rows(expertise)))

    page("/experience/", f"Experience | {SITE['name']}", "Data Scientist at Loyal Source, with experience in enterprise AI, fleet and safety analytics, doctoral research and statistics instruction.",
         head("Experience", "Enterprise AI and data science in practice, backed by doctoral research and years of teaching statistics.")
         + f'<div class="wrap" style="padding-bottom:var(--gap)">{experience_rows(experience)}</div>')

    page("/projects/", f"Projects | {SITE['name']}", "Featured AI and data science projects, plus an archive of academic work in statistics and machine learning.",
         head("Projects", "Working applications first, followed by the academic projects that came before them.")
         + section("Featured projects" if len(projects) > 1 else "Featured project", "".join(map(feature, projects)))
         + section("Academic Project Archive", f'<ul class="grid">{"".join(map(archive_card, archive))}</ul>', ("Archive on GitHub", ARCHIVE_REPO), "archive"))
    for p in projects:
        project_page(p)
    for p in archive:
        archive_page(p)

    facts = "".join(f"<li><h3>{escape(a)}</h3><p>{escape(b)}</p></li>" for a, b in research["facts"])
    abstract = paragraphs((SRC / "abstract.md").read_text(encoding="utf-8").strip().split("\n\n"))
    publications = section("Publications", bullets(research["publications"])) if research["publications"] else ""
    page("/research/", f"Research | {SITE['name']}", "Doctoral research on large language models and networks: edge prediction, synthetic language and adaptive node generation.",
         head("Research", "My doctoral work studies how large language models reason over, generate and adapt language within networks.")
         + section("Dissertation", f"""<p>{escape(research['title'])}</p><ul class="actions" style="margin-bottom:2.5rem">{button('Read the dissertation', research['record'], True)}{button('Go to the abstract', '#abstract')}</ul><ul class="rows">{facts}</ul>""")
         + "".join(study(s, research["record"]) for s in research["studies"]) + publications
         + section("Abstract", f'<div class="abstract"><div class="prose">{abstract}</div></div>', None, "abstract"))

    degrees = "".join(f"<li><h2>{escape(d['degree'])}</h2><div><p>{escape(d['school'])}, {d['year']}</p><p>{escape(d['detail'])}</p>"
                      f"{more_link(d)}</div></li>" for d in education["degrees"])
    certs = "".join(f"<li><h3>{escape(c['name'])}</h3><p>{escape(c['issuer'])}, {c['year']}</p></li>" for c in education["certifications"])
    page("/education/", f"Education | {SITE['name']}", "Ph.D. in Big Data Analytics and B.S. in Statistics from the University of Central Florida.",
         head("Education") + f'<div class="wrap" style="padding-bottom:var(--gap)"><ul class="rows">{degrees}</ul></div>'
         + (section("Certifications", f'<ul class="rows">{certs}</ul>') if certs else ""))

    page("/contact/", f"Contact | {SITE['name']}", "How to reach Nathan Gonzalez, Data Scientist.",
         head("Contact", "For roles, collaborations or questions about my work, LinkedIn is the best place to reach me." if not SITE["email"]
              else "For roles, collaborations or questions about my work, get in touch.")
         + f'<div class="wrap" style="padding-bottom:var(--gap)">{contact}</div>')

    page("/404.html", f"Page not found | {SITE['name']}", "This page does not exist.",
         head("Page not found", "The link may be out of date. Try the [home page](/) or the [projects](/projects/)."), listed=False)

    (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                      + "".join(f"<url><loc>{u}</loc></url>\n" for u in PAGES) + "</urlset>\n", encoding="utf-8")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE['url']}/sitemap.xml\n", encoding="utf-8")
    (ROOT / ".nojekyll").touch()
    print(f"Built {len(PAGES)} pages and 404.html")


if __name__ == "__main__":
    build()
