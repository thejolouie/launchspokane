#!/usr/bin/env python3
"""Build launchspokane.com into _site/.

    python3 tools/build.py            # production: published guides only
    python3 tools/build.py --drafts   # preview: drafts too, with their fact-check list

Standard library only. Content lives in content/, static files in static/.
"""
import html, json, re, shutil, sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "_site"
SITE = json.loads((ROOT / "content/site.json").read_text())
PREVIEW = "--preview" in sys.argv  # relative links, for previewing as plain files
DRAFTS = "--drafts" in sys.argv or PREVIEW
BASE = f"https://{SITE['domain']}"
V = "1"  # bump after CSS changes
CATS = {"Start": "Getting started", "Resources": "Local help", "Grow": "Growing", "AI": "Using AI"}

esc = lambda s: html.escape(str(s), quote=True)


# ---------- content ----------

def parse_guide(path):
    head, body = path.read_text().split("\n---\n", 1)
    meta, key = {}, None
    for line in head.splitlines():
        if line.startswith("- ") and key:
            meta.setdefault(key, []).append(line[2:].strip())
        elif ":" in line:
            key, val = line.split(":", 1)
            key, val = key.strip(), val.strip()
            meta[key] = val if val else []
    meta["slug"] = path.stem
    meta["body"] = body
    meta["sources"] = [dict(zip(("name", "url"), [p.strip() for p in s.split("|", 1)])) for s in meta.get("sources", [])]
    meta.setdefault("checks", [])
    return meta


def inline(s):
    s = esc(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*(?!\s)(.+?)\*", r"<em>\1</em>", s)
    def link(m):
        text, url = m.group(1), m.group(2)
        ext = url.startswith("http") and SITE["domain"] not in url
        rel = ' rel="noopener"' if ext else ""
        return f'<a href="{url}"{rel}>{text}</a>'
    return re.sub(r"\[(.+?)\]\((\S+?)\)", link, s)


def markdown(md):
    out, para, lst, toc = [], [], None, []
    def flush():
        nonlocal para, lst
        if para:
            out.append(f"<p>{inline(' '.join(para))}</p>"); para = []
        if lst:
            tag = lst[0]
            out.append(f"<{tag}>" + "".join(f"<li>{inline(i)}</li>" for i in lst[1]) + f"</{tag}>"); lst = None
    for line in md.splitlines():
        s = line.strip()
        if not s:
            flush(); continue
        if s.startswith("## ") or s.startswith("### "):
            flush()
            lvl = 2 if s.startswith("## ") else 3
            text = s[lvl + 1:]
            anchor = re.sub(r"[^a-z0-9]+", "-", re.sub(r"^\d+\.\s*", "", text.lower())).strip("-")
            if lvl == 2: toc.append((anchor, text))
            out.append(f'<h{lvl} id="{anchor}">{inline(text)}</h{lvl}>')
        elif s.startswith("> "):
            flush(); out.append(f'<aside class="note">{inline(s[2:])}</aside>')
        elif re.match(r"^[-*] ", s):
            if para: flush()
            if not lst or lst[0] != "ul": flush(); lst = ["ul", []]
            lst[1].append(s[2:])
        elif re.match(r"^\d+\. ", s):
            if para: flush()
            if not lst or lst[0] != "ol": flush(); lst = ["ol", []]
            lst[1].append(re.sub(r"^\d+\. ", "", s))
        else:
            if lst: flush()
            para.append(s)
    flush()
    return "\n".join(out), toc


def nice_date(d):
    y, m, dd = map(int, d.split("-"))
    return date(y, m, dd).strftime("%B %-d, %Y")


guides = [parse_guide(p) for p in sorted((ROOT / "content/guides").glob("*.md"))]
guides = [g for g in guides if g.get("status") == "published" or DRAFTS]
guides.sort(key=lambda g: g["date"], reverse=True)


# ---------- layout ----------

def wordmark():
    if SITE.get("logo"):
        return f'<img src="{esc(SITE["logo"])}" alt="{esc(SITE["name"])}" height="40">'
    return ('<svg class="mark" viewBox="0 0 40 40" aria-hidden="true"><circle cx="20" cy="20" r="19" fill="var(--river)"/>'
            '<path d="M8 27 Q14 21 20 25 T32 23 L32 32 L8 32Z" fill="var(--foam)"/>'
            '<path d="M13 26 L20 9 L27 26" fill="none" stroke="var(--lilac)" stroke-width="2.6" stroke-linejoin="round"/></svg>'
            f'<span>{esc(SITE["name"])}</span>')


def page(title, desc, path, body, *, schema=None, cls=""):
    canonical = BASE + path
    full = title if title == SITE["name"] else f"{title} | {SITE['name']}"
    ld = f'<script type="application/ld+json">{json.dumps(schema)}</script>' if schema else ""
    nav = [("/guides/", "Guides"), ("/#local-help", "Local help"), ("/#workshops", "Workshops"), ("/about/", "About")]
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{canonical}">
<meta property="og:title" content="{esc(full)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}"><meta property="og:type" content="website">
<link rel="icon" href="/img/icon.svg" type="image/svg+xml">
<link rel="alternate" type="application/rss+xml" title="{esc(SITE['name'])} guides" href="/feed.xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,500..800&family=Source+Serif+4:opsz,wght@8..60,400;8..60,600&display=swap">
<link rel="stylesheet" href="/css/site.css?v={V}">{ld}
</head><body class="{cls}">
<header class="top"><div class="wrap">
<a class="brand" href="/">{wordmark()}</a>
<nav>{''.join(f'<a href="{h}">{t}</a>' for h, t in nav)}</nav>
</div></header>
<main>{body}</main>
<footer class="foot"><div class="wrap">
<div><a class="brand" href="/">{wordmark()}</a><p>{esc(SITE['tagline'])}</p></div>
<div><h2>Read</h2><a href="/guides/">All guides</a><a href="/feed.xml">RSS feed</a></div>
<div><h2>About</h2><a href="/about/">Who runs this</a><a href="/about/#how-we-write">How we write guides</a><a href="mailto:{esc(SITE['contact_email'])}">{esc(SITE['contact_email'])}</a></div>
<p class="small">Launch Spokane is run by the team behind <a href="https://arcanedesigner.com/">Arcane Designer</a>. We’re not affiliated with the City of Spokane. Check fees and rules with the agency before you file.</p>
</div></footer>
</body></html>"""


def card(g):
    return f"""<a class="card" href="/guides/{g['slug']}/">
<span class="cat">{esc(CATS.get(g.get('category'), g.get('category', 'Guide')))}</span>
<h3>{esc(g['title'])}</h3><p>{esc(g['summary'])}</p>
{'<span class="draft-tag">Draft</span>' if g.get('status') != 'published' else ''}</a>"""


HERO = (ROOT / "tools/hero.svg").read_text()


def home():
    steps = [("Pick a structure", "Sole proprietor or LLC"), ("Get an EIN", "Free from the IRS"),
             ("License + city endorsement", "One state application"), ("Set up taxes", "B&amp;O and sales tax"),
             ("Free advice", "SBDC, SCORE, library"), ("Get found", "Google profile and a site")]
    help_ = [("Washington SBDC", "Free one-on-one business advising", "https://wsbdc.org/"),
             ("SCORE Spokane", "Volunteer mentors who’ve run businesses", "https://www.score.org/wa/spokane/"),
             ("StartUp Spokane", "Free consultations with local pros", "https://startupspokane.com/"),
             ("Spokane Public Library", "Business plan software and market research", "https://www.spokanelibrary.org/business"),
             ("SIMBA", "Coaching and grant help for independents", "https://www.spokaneindependent.org/"),
             ("Greater Spokane Inc.", "The region’s chamber of commerce", "https://greaterspokane.org/")]
    latest = "".join(card(g) for g in guides[:6]) or '<p class="empty">The first guides are on their way.</p>'
    body = f"""
<section class="hero"><div class="wrap hero-grid">
<div class="hero-text">
<h1>Start and grow a business in Spokane</h1>
<p class="lede">Plain-English guides to licenses, free local help, marketing and the tools that save you time. Written for people building something here, checked against the source.</p>
<div class="actions"><a class="btn" href="/guides/start-a-business-in-spokane/">Start with the checklist</a><a class="btn ghost" href="/guides/">Browse all guides</a></div>
</div>
<figure class="hero-art">{HERO}<figcaption>Spokane Falls, under the Monroe Street Bridge</figcaption></figure>
</div></section>

<section class="band steps-band"><div class="wrap">
<h2>Opening a business in Spokane, in six steps</h2>
<ol class="steps">{''.join(f'<li><strong>{t}</strong><span>{s}</span></li>' for t, s in steps)}</ol>
<a class="more" href="/guides/start-a-business-in-spokane/">Read the full checklist</a>
</div></section>

<section class="band"><div class="wrap">
<div class="head-row"><h2>Latest guides</h2><a class="more" href="/guides/">All guides</a></div>
<div class="cards">{latest}</div>
</div></section>

<section class="band help-band" id="local-help"><div class="wrap">
<h2>Free help, right here in town</h2>
<p class="sub">You don’t need to pay a consultant to get good advice in Spokane. Start with these.</p>
<ul class="help">{''.join(f'<li><a href="{u}" rel="noopener"><strong>{n}</strong><span>{d}</span></a></li>' for n, d, u in help_)}</ul>
<a class="more" href="/guides/spokane-small-business-resources/">The full list, with what each is good for</a>
</div></section>

<section class="band workshop-band" id="workshops"><div class="wrap two">
<div><h2>AI Monday Live</h2>
<p>Free, hands-on workshops for Spokane owners and marketers. Bring a laptop and one task you hate doing. You leave with it done and a way to do it faster next time.</p>
<p class="small">Dates and venue to be announced.</p></div>
<div class="signup"><h3>Get the free 7-day AI guide</h3>
<p>One short lesson a day, built for small business owners. Free, from the team behind Launch Spokane.</p>
<a class="btn" href="{esc(SITE['free_guide_url'])}">Get the free guide</a></div>
</div></section>
"""
    schema = {"@context": "https://schema.org", "@type": "WebSite", "name": SITE["name"], "url": BASE + "/"}
    return page(SITE["name"], SITE["tagline"], "/", body, schema=schema, cls="home")


def guide_page(g):
    content, toc = markdown(g["body"])
    kit = SITE["kits"].get(g.get("kit", ""))
    draft = ""
    if g.get("status") != "published":
        draft = ('<aside class="draft"><strong>Draft preview: check these before publishing</strong><ul>'
                 + "".join(f"<li>{inline(c)}</li>" for c in g["checks"]) + "</ul></aside>")
    sources = "".join(f'<li><a href="{esc(s["url"])}" rel="noopener">{esc(s["name"])}</a></li>' for s in g["sources"])
    num = re.compile(r"^\d+\.\s*")
    tocs = "".join(f'<a href="#{a}">{esc(num.sub("", t))}</a>' for a, t in toc)
    kitbox = (f'<aside class="kit"><h2>Want help with the AI part?</h2><p>{esc(kit["name"])} is made by Arcane Designer, the team that runs Launch Spokane. '
              f'It’s optional: everything in this guide works without it.</p><a href="{esc(kit["url"])}">See {esc(kit["name"])}</a></aside>') if kit else ""
    body = f"""
<article class="guide">
<header class="guide-head"><div class="wrap narrow">
<a class="crumb" href="/guides/">Guides</a> <span class="cat">{esc(CATS.get(g.get('category'), ''))}</span>
<h1>{esc(g['title'])}</h1><p class="lede">{esc(g['summary'])}</p>
<p class="meta">Updated {nice_date(g.get('updated') or g['date'])} · Checked against official sources</p>
</div></header>
<div class="wrap guide-grid">
<nav class="toc" aria-label="On this page"><h2>On this page</h2>{tocs}</nav>
<div class="prose">{draft}{content}
<section class="sources"><h2 id="sources">Sources</h2><ul>{sources}</ul>
<p class="small">Fees and rules change. If something here is out of date, email <a href="mailto:{esc(SITE['contact_email'])}">{esc(SITE['contact_email'])}</a> and we’ll fix it.</p></section>
{kitbox}</div>
</div></article>"""
    schema = {"@context": "https://schema.org", "@type": "Article", "headline": g["title"], "description": g["summary"],
              "datePublished": g["date"], "dateModified": g.get("updated") or g["date"],
              "publisher": {"@type": "Organization", "name": SITE["name"], "url": BASE},
              "mainEntityOfPage": f"{BASE}/guides/{g['slug']}/"}
    return page(g["title"], g["summary"], f"/guides/{g['slug']}/", body, schema=schema, cls="guide-page")


def guides_index():
    groups = ""
    for key, label in CATS.items():
        items = [g for g in guides if g.get("category") == key]
        if items:
            groups += f'<h2>{label}</h2><div class="cards">{"".join(card(g) for g in items)}</div>'
    body = f"""<section class="band page-head"><div class="wrap"><h1>Guides</h1>
<p class="lede">Practical, local and checked against the source. New guides most weeks.</p></div></section>
<section class="band"><div class="wrap">{groups or '<p class="empty">The first guides are on their way.</p>'}</div></section>"""
    return page("Guides", "Practical guides to starting and growing a business in Spokane.", "/guides/", body)


def about():
    body = f"""<section class="band page-head"><div class="wrap"><h1>Who runs Launch Spokane</h1>
<p class="lede">A local guide for people starting and growing businesses here, made by Spokane people.</p></div></section>
<section class="band"><div class="wrap narrow prose">
<p>Launch Spokane is run by Jordan and Nathan, the brothers behind <a href="https://arcanedesigner.com/">Arcane Designer</a>, which makes step-by-step AI kits for small businesses. We started this site because the same questions kept coming up: what license do I need, who gives free advice, how do I get found online. The answers were scattered across a dozen agency websites.</p>
<p>Some guides mention an Arcane Designer kit where it genuinely helps with a step. We’ll always say when we’re pointing to our own product, and every guide works without buying anything.</p>
<h2 id="how-we-write">How we write guides</h2>
<ul>
<li><strong>Sources first.</strong> Fees, rules and deadlines come from the agency’s own page, linked at the bottom of every guide.</li>
<li><strong>People check every fact.</strong> We use AI to research and draft, then a person checks each local fact against its source before anything is published.</li>
<li><strong>Kept current.</strong> We re-check published guides regularly and show the date each was last updated.</li>
<li><strong>No paid placements.</strong> Nobody pays to be listed in a guide.</li>
</ul>
<h2>Get in touch</h2>
<p>Spotted something out of date, or want your Spokane business featured? Email <a href="mailto:{esc(SITE['contact_email'])}">{esc(SITE['contact_email'])}</a>.</p>
</div></section>"""
    return page("About", "Who runs Launch Spokane and how we write our guides.", "/about/", body)


def not_found():
    body = """<section class="band page-head"><div class="wrap"><h1>That page isn’t here</h1>
<p class="lede">It may have moved. Try the <a href="/guides/">guides</a> or go <a href="/">home</a>.</p></div></section>"""
    return page("Page not found", "Page not found.", "/404.html", body)


# ---------- write ----------

def relativize(rel, text):
    up = "../" * rel.count("/") or "./"
    def fix(m):
        attr, path, query, frag = m.group(1), m.group(2), m.group(3) or "", m.group(4) or ""
        if path == "" or path.endswith("/"):
            path += "index.html"
        return f'{attr}="{up}{path}{query}{frag}"'
    return re.sub(r'(href|src)="/(?!/)([^"#?]*)(\?[^"#]*)?(#[^"]*)?"', fix, text)


def write(rel, text):
    if PREVIEW and rel.endswith(".html"):
        text = relativize(rel, text)
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


if OUT.exists():
    shutil.rmtree(OUT)
shutil.copytree(ROOT / "static", OUT)
write("index.html", home())
write("guides/index.html", guides_index())
write("about/index.html", about())
write("404.html", not_found())
for g in guides:
    write(f"guides/{g['slug']}/index.html", guide_page(g))
write("CNAME", SITE["domain"] + "\n")

urls = ["/", "/guides/", "/about/"] + [f"/guides/{g['slug']}/" for g in guides]
write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
      + "".join(f"<url><loc>{BASE}{u}</loc></url>" for u in urls) + "</urlset>\n")
write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n")
items = "".join(f"<item><title>{esc(g['title'])}</title><link>{BASE}/guides/{g['slug']}/</link><guid>{BASE}/guides/{g['slug']}/</guid>"
                f"<description>{esc(g['summary'])}</description><pubDate>{date.fromisoformat(g['date']).strftime('%a, %d %b %Y')} 08:00:00 -0800</pubDate></item>"
                for g in guides[:20])
write("feed.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>{esc(SITE["name"])}</title>'
      f"<link>{BASE}/</link><description>{esc(SITE['tagline'])}</description>{items}</channel></rss>\n")

print(f"Built {len(guides)} guide(s) into _site/{' (drafts included)' if DRAFTS else ''}")
