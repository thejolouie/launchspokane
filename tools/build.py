#!/usr/bin/env python3
"""Build launchspokane.com into _site/.

    python3 tools/build.py            # production: approved posts dated today or earlier, published guides
    python3 tools/build.py --drafts   # everything, with fact-check boxes and draft/scheduled tags
    python3 tools/build.py --preview  # --drafts plus relative links, to open the files directly

Standard library only. Content lives in content/, static files in static/.
Posts publish themselves: a post with status: approved goes live on its date (Pacific time)
because the GitHub Action rebuilds the site every morning.
"""
import hashlib, html, json, os, re, shutil, sys
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "_site"
SITE = json.loads((ROOT / "content/site.json").read_text())
PREVIEW = "--preview" in sys.argv
DRAFTS = "--drafts" in sys.argv or PREVIEW
TODAY = datetime.now(ZoneInfo("America/Los_Angeles")).date()
BASE = (os.environ.get("SITE_URL") or f"https://{SITE['domain']}").rstrip("/")  # Pages sets SITE_URL: github.io address until the custom domain is on
PATH = re.sub(r"^https?://[^/]+", "", BASE)  # "/launchspokane" on github.io, "" on the custom domain
V = "3"  # bump after CSS changes
GUIDE_CATS = {"Start": "Getting started", "Resources": "Local help", "Grow": "Growing", "AI": "Using AI"}
RESOURCES = json.loads((ROOT / "content/resources.json").read_text())
AD = SITE["arcane"]
NUM = re.compile(r"^\d+\.\s*")

esc = lambda s: html.escape(str(s), quote=True)


# ---------- content ----------

def parse(path):
    head, body = path.read_text().split("\n---\n", 1)
    meta, key = {}, None
    for line in head.splitlines():
        if line.startswith("- ") and key:
            meta.setdefault(key, []).append(line[2:].strip())
        elif ":" in line and not line.startswith(" "):
            key, val = line.split(":", 1)
            key, val = key.strip(), val.strip()
            meta[key] = val if val else []
    pairs = lambda k: [[p.strip() for p in s.split("|")] for s in meta.get(k, [])]
    meta["slug"] = re.sub(r"^\d{4}-\d{2}-\d{2}-", "", path.stem)
    meta["body"] = body
    meta["sources"] = [{"name": a, "url": b} for a, b, *_ in pairs("sources")]
    meta["faq"] = [(a, b) for a, b, *_ in pairs("faq")]
    meta["stats"] = [(a, b) for a, b, *_ in pairs("stats")]
    meta["chart"] = [(a, float(b), (c[0] if c else b)) for a, b, *c in pairs("chart")]
    meta.setdefault("checks", [])
    meta["day"] = date.fromisoformat(meta["date"])
    return meta


def inline(s):
    s = esc(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*(?!\s)(.+?)\*", r"<em>\1</em>", s)
    def link(m):
        text, url = m.group(1), m.group(2)
        rel = ' rel="noopener"' if url.startswith("http") and SITE["domain"] not in url else ""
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
            anchor = re.sub(r"[^a-z0-9]+", "-", NUM.sub("", text.lower())).strip("-")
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


nice = lambda d: d.strftime("%A, %B %-d, %Y")
short = lambda d: d.strftime("%b %-d, %Y")

guides = [parse(p) for p in sorted((ROOT / "content/guides").glob("*.md"))]
guides = [g for g in guides if g.get("status") == "published" or DRAFTS]
guides.sort(key=lambda g: g["day"], reverse=True)
for g in guides: g["section"] = "guides"

all_posts = sorted((parse(p) for p in (ROOT / "content/blog").glob("*.md")), key=lambda p: p["day"])
for i, p in enumerate(all_posts, 1):
    p["n"], p["section"] = i, "blog"
    if i < SITE.get("arcane_from_post", 5) and ("arcane" in p["body"].lower() or p.get("arcane")):
        sys.exit(f"STOP: post {i} ({p['slug']}) mentions Arcane Designer before post {SITE['arcane_from_post']}.")
live = lambda p: p.get("status") in ("approved", "published") and p["day"] <= TODAY
posts = [p for p in all_posts if DRAFTS or live(p)]
posts.sort(key=lambda p: p["day"], reverse=True)


# ---------- graphics ----------

def mark(ring="var(--char)", size=34, cls="mark"):
    return (f'<svg class="{cls}" viewBox="0 0 100 100" width="{size}" height="{size}" aria-hidden="true">'
            f'<circle cx="50" cy="50" r="40" fill="none" stroke="{ring}" stroke-width="10"/>'
            f'<path d="M34 66 L63 37 M41 36 H64 V59" fill="none" stroke="{ring}" stroke-width="11" stroke-linecap="round" stroke-linejoin="round"/></svg>')


ICONS = {  # simple line icons for covers, 0..100 box
    "Deadlines": '<rect x="14" y="20" width="72" height="66" rx="6"/><path d="M14 38 H86 M32 12 V28 M68 12 V28 M30 54 h8 M46 54 h8 M62 54 h8 M30 70 h8 M46 70 h8"/>',
    "Money": '<circle cx="50" cy="50" r="36"/><path d="M60 36 Q50 28 40 36 Q34 44 46 49 L54 52 Q66 57 60 65 Q50 72 40 64 M50 22 V30 M50 70 V78"/>',
    "How-to": '<path d="M20 30 h14 M20 50 h14 M20 70 h14 M44 30 h36 M44 50 h36 M44 70 h24"/>',
    "Startups": '<path d="M50 12 Q72 30 66 62 L34 62 Q28 30 50 12Z M34 62 L24 78 L40 70 M66 62 L76 78 L60 70 M44 70 L50 88 L56 70"/><circle cx="50" cy="38" r="7"/>',
    "Resources": '<path d="M50 88 Q22 56 22 38 A28 28 0 0 1 78 38 Q78 56 50 88Z"/><circle cx="50" cy="38" r="10"/>',
    "AI": '<path d="M50 14 L57 43 L86 50 L57 57 L50 86 L43 57 L14 50 L43 43Z"/>',
}
ICONS.update({"Spotlight": ICONS["Startups"], "New in town": ICONS["Resources"], "Funding": ICONS["Money"],
              "Scene": '<path d="M50 14 L57 43 L86 50 L57 57 L50 86 L43 57 L14 50 L43 43Z"/>'})


def cover(p, w=1200, h=600):
    """Brand cover: yellow field, giant cropped logo ring, the post's key figure, category strip."""
    seed = int(hashlib.md5(p["slug"].encode()).hexdigest(), 16)
    cx, cy, r = 930 + seed % 110, 210 + (seed >> 8) % 140, 290 + (seed >> 16) % 60
    icon = ICONS.get(p.get("category"), ICONS["How-to"])
    fig = p["stats"][0] if p["stats"] else None
    figure = (f'<text x="72" y="330" font-family="Oswald,Arial Narrow,sans-serif" font-weight="600" font-size="{150 if len(fig[1]) < 7 else 110}" fill="#313640" stroke="#fff649" stroke-width="14" paint-order="stroke">{esc(fig[1])}</text>'
              f'<text x="76" y="392" font-family="Source Sans 3,Arial,sans-serif" font-weight="700" font-size="34" fill="#313640" stroke="#fff649" stroke-width="12" paint-order="stroke" stroke-linejoin="round">{esc(fig[0][:40])}</text>') if fig else ""
    return f"""<svg viewBox="0 0 {w} {h}" role="img" aria-label="{esc(p.get('category', 'Post'))} graphic: {esc(fig[1] + ' ' + fig[0] if fig else p['title'])}">
<rect width="{w}" height="{h}" fill="#fff649"/>
<g transform="translate({cx} {cy})" stroke="#313640" fill="none" stroke-linecap="round" stroke-linejoin="round" opacity=".92">
<circle r="{r}" stroke-width="{r*0.2:.0f}"/>
<path d="M{-r*0.4:.0f} {r*0.4:.0f} L{r*0.3:.0f} {-r*0.3:.0f} M{-r*0.22:.0f} {-r*0.32:.0f} H{r*0.32:.0f} V{r*0.22:.0f}" stroke-width="{r*0.22:.0f}"/>
</g>
<rect x="0" y="{h-92}" width="{w}" height="92" fill="#313640"/>
<g transform="translate(72 {h-78}) scale(.64)" stroke="#fff649" stroke-width="7" fill="none" stroke-linecap="round" stroke-linejoin="round">{icon}</g>
<text x="152" y="{h-34}" font-family="Oswald,Arial Narrow,sans-serif" font-size="32" letter-spacing="4" fill="#fff649">{esc(p.get('category', '').upper())}  ·  LAUNCH SPOKANE</text>
<g transform="translate(72 72)">{mark('#313640', 96, 'm')}</g>
{figure}
</svg>"""


# ---------- layout ----------

def wordmark(ring="var(--char)"):
    if SITE.get("logo"):
        return f'<img src="{esc(SITE["logo"])}" alt="{esc(SITE["name"])}" height="40">'
    return mark(ring) + f'<span>{esc(SITE["name"])}</span>'


def page(title, desc, path, body, *, schema=None, cls="", og_type="website"):
    canonical = BASE + path
    full = title if title == SITE["name"] else f"{title} | {SITE['name']}"
    ld = "".join(f'<script type="application/ld+json">{json.dumps(s, ensure_ascii=False)}</script>' for s in (schema or []))
    nav = [("/blog/", "Stories"), ("/resources/", "Resources"), ("/guides/", "Guides"), ("/about/", "About")]
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{canonical}">
<meta property="og:title" content="{esc(full)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}"><meta property="og:type" content="{og_type}">
<meta property="og:image" content="{BASE}{SITE.get('og_image', '')}"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/img/icon.svg" type="image/svg+xml">
<link rel="alternate" type="application/rss+xml" title="{esc(SITE['name'])}" href="/feed.xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Oswald:wght@400;500;600&family=Source+Sans+3:wght@400;600;700&display=swap">
<link rel="stylesheet" href="/css/site.css?v={V}">{ld}
</head><body class="{cls}">
<header class="top"><div class="wrap">
<a class="brand" href="/">{wordmark()}</a>
<nav>{''.join(f'<a href="{h}">{t}</a>' for h, t in nav)}</nav>
</div></header>
<main>{body}</main>
<footer class="foot"><div class="wrap">
<div><a class="brand" href="/">{wordmark('var(--yellow)')}</a><p>{esc(SITE['tagline'])} New stories every {esc(SITE['blog_days'])}.</p></div>
<div><h2>Explore</h2><a href="/blog/">Stories</a><a href="/resources/">Resources</a><a href="/guides/">Guides</a><a href="/feed.xml">RSS feed</a></div>
<div><h2>About</h2><a href="/about/">Who runs this</a><a href="/about/#how-we-write">How we write</a><a href="mailto:{esc(SITE['contact_email'])}">{esc(SITE['contact_email'])}</a></div>
<p class="small">Launch Spokane is made in Spokane by the team behind <a href="{AD['url']}">{AD['name']}</a>. Nobody pays to be featured. Not affiliated with the City of Spokane: check fees and rules with the agency before you file.</p>
</div></footer>
</body></html>"""


def status_tag(p):
    if p["section"] == "blog" and p.get("status") in ("approved", "published"):
        return "" if p["day"] <= TODAY else f'<span class="draft-tag">Goes live {p["day"].strftime("%a %b %-d")}</span>'
    if p["section"] == "guides" and p.get("status") == "published":
        return ""
    return f'<span class="draft-tag">Draft{(" · " + p["day"].strftime("%a %b %-d")) if p["section"] == "blog" else ""}</span>'


def card(p):
    is_post = p["section"] == "blog"
    label = p.get("category", "Post") if is_post else GUIDE_CATS.get(p.get("category"), "Guide")
    art = f'<span class="cover">{cover(p)}</span>' if is_post else ""
    when = f'<time datetime="{p["date"]}">{short(p["day"])}</time>' if is_post else ""
    return f"""<a class="card" href="/{p['section']}/{p['slug']}/">{art}<span class="body">
<span class="cat">{esc(label)}</span><h3>{esc(p['title'])}</h3><p>{esc(p['summary'])}</p>{when}</span>{status_tag(p)}</a>"""


HERO = (ROOT / "tools/hero.svg").read_text()


def home():
    steps = [("Pick a structure", "Sole proprietor or LLC"), ("Get an EIN", "Free from the IRS"),
             ("License + city endorsement", "One state application"), ("Set up taxes", "B&amp;O and sales tax"),
             ("Free advice", "SBDC, SCORE, library"), ("Get found", "Google profile and a site")]
    latest = "".join(card(p) for p in posts[:3]) or '<p class="empty">The first stories are on their way.</p>'
    cats = "".join(f'<li><a href="/resources/#{c["id"]}"><strong>{esc(c["title"])}</strong><span>{len(c["items"])} links · {esc(c["intro"])}</span></a></li>' for c in RESOURCES)
    n_links = sum(len(c["items"]) for c in RESOURCES)
    body = f"""
<section class="hero"><div class="wrap hero-grid">
<div class="hero-text">
<h1>What Spokane’s entrepreneurs are building</h1>
<p class="lede">Stories about local founders, new businesses and startups every {esc(SITE['blog_days'])}, plus every resource we can find for starting a business here. All in one place.</p>
<div class="actions"><a class="btn" href="/blog/">Read the stories</a><a class="btn ghost" href="/resources/">Start a business here</a></div>
</div>
<figure class="hero-art">{HERO}<figcaption>SPOKANE FALLS · MONROE STREET BRIDGE</figcaption></figure>
</div></section>

<section class="band"><div class="wrap">
<div class="head-row"><h2>Latest stories</h2><a class="more" href="/blog/">All stories</a></div>
<div class="cards">{latest}</div>
</div></section>

<section class="band help-band" id="resources"><div class="wrap">
<h2>Starting something? Everything’s here</h2>
<p class="sub">{n_links} hand-checked links for Spokane founders: where to register, free mentors, startup programs, coworking, events and free tools.</p>
<ul class="help">{cats}</ul>
<a class="more" href="/resources/">See every resource</a>
</div></section>

<section class="band steps-band"><div class="wrap">
<h2>Opening a business in Spokane, in six steps</h2>
<ol class="steps">{''.join(f'<li><strong>{t}</strong><span>{s}</span></li>' for t, s in steps)}</ol>
<a class="more" href="/guides/start-a-business-in-spokane/">Read the full checklist</a>
</div></section>

<section class="band" id="feature"><div class="wrap two">
<div><h2>Know someone building something cool?</h2>
<p>We feature Spokane founders, new openings, local wins and the people behind them. Nobody pays to be featured.</p></div>
<div class="signup"><h3>Tell us about them</h3>
<p>Send a name, a link and one sentence on why they’re worth a story.</p>
<a class="btn" href="mailto:{esc(SITE['contact_email'])}?subject=Story%20idea">Email {esc(SITE['contact_email'])}</a></div>
</div></section>
"""
    org = {"@context": "https://schema.org", "@type": "Organization", "name": SITE["name"], "url": BASE + "/",
           "logo": BASE + "/img/brand/ls-profile-pic.png", "email": SITE["contact_email"],
           "areaServed": {"@type": "City", "name": "Spokane, Washington"},
           "description": f"{SITE['tagline']} Made by the team behind {AD['name']}.",
           "founder": [{"@type": "Person", "name": "Jordan"}, {"@type": "Person", "name": "Nathan"}]}
    site = {"@context": "https://schema.org", "@type": "WebSite", "name": SITE["name"], "url": BASE + "/"}
    return page(SITE["name"], SITE["tagline"], "/", body, schema=[org, site], cls="home")


def resources_page():
    toc = "".join(f'<a href="#{c["id"]}">{esc(c["title"])}</a>' for c in RESOURCES)
    groups = ""
    for c in RESOURCES:
        items = "".join(f'<li><a href="{esc(i["url"])}"{" rel=\"noopener\"" if i["url"].startswith("http") else ""}><strong>{esc(i["name"])}</strong></a><span>{esc(i["what"])}</span></li>' for i in c["items"])
        groups += f'<section class="res" id="{c["id"]}"><h2>{esc(c["title"])}</h2><p class="sub">{esc(c["intro"])}</p><ul>{items}</ul></section>'
    body = f"""<section class="band page-head"><div class="wrap"><h1>Resources for starting a business in Spokane</h1>
<p class="lede">The one-stop list: where to register, who gives free advice, startup programs, places to work and ways to meet the scene. We check every link.</p></div></section>
<div class="wrap guide-grid"><nav class="toc" aria-label="Sections"><h2>Sections</h2>{toc}</nav>
<div class="prose">{groups}<p class="small">Missing something? Email <a href="mailto:{esc(SITE['contact_email'])}">{esc(SITE['contact_email'])}</a>.</p></div></div>"""
    schema = [{"@context": "https://schema.org", "@type": "ItemList", "name": "Resources for starting a business in Spokane",
               "itemListElement": [{"@type": "ListItem", "position": n + 1, "name": i["name"], "url": i["url"] if i["url"].startswith("http") else BASE + i["url"]}
                                   for n, i in enumerate(i for c in RESOURCES for i in c["items"])]}]
    return page("Resources", "Every resource for starting a business in Spokane, in one place.", "/resources/", body, schema=schema)


def article(p):
    is_post = p["section"] == "blog"
    content, toc = markdown(p["body"])
    path = f"/{p['section']}/{p['slug']}/"
    draft = ""
    if p.get("checks") and DRAFTS:
        draft = ('<aside class="draft"><strong>Check before approving</strong><ul>'
                 + "".join(f"<li>{inline(c)}</li>" for c in p["checks"]) + "</ul></aside>")
    answer = f'<section class="answer"><h2>Quick answer</h2><p>{inline(p["answer"])}</p></section>' if p.get("answer") else ""
    stats = ('<div class="stats">' + "".join(f'<div class="stat"><b>{esc(v)}</b><span>{esc(k)}</span></div>' for k, v in p["stats"]) + "</div>") if p["stats"] else ""
    chart = ""
    if p["chart"]:
        top = max(v for _, v, _ in p["chart"]) or 1
        chart = (f'<figure class="chart"><h3>{esc(p.get("chart_title", ""))}</h3>'
                 + "".join(f'<div class="row"><span>{esc(k)}</span><div class="bar"><i style="width:{max(v / top * 100, 2):.1f}%"></i><em>{esc(d)}</em></div></div>' for k, v, d in p["chart"])
                 + (f'<figcaption class="small">{esc(p["chart_note"])}</figcaption>' if p.get("chart_note") else "") + "</figure>")
    faq = ('<section class="faq"><h2 id="faq">Questions people ask</h2>' + "".join(f"<h3>{esc(q)}</h3><p>{inline(a)}</p>" for q, a in p["faq"]) + "</section>") if p["faq"] else ""
    if p["faq"]: toc.append(("faq", "Questions people ask"))
    sources = "".join(f'<li><a href="{esc(s["url"])}" rel="noopener">{esc(s["name"])}</a></li>' for s in p["sources"])
    tocs = "".join(f'<a href="#{a}">{esc(NUM.sub("", t))}</a>' for a, t in toc)
    kitbox = (f'<aside class="kit"><h2>From the team behind Launch Spokane</h2><p>{inline(p["arcane"])}</p>'
              f'<a href="{AD["url"]}">Visit {esc(AD["name"])}</a></aside>') if p.get("arcane") else ""
    label = esc(p.get("category", "")) if is_post else esc(GUIDE_CATS.get(p.get("category"), ""))
    when = f'{"Published" if is_post else "Updated"} {nice(date.fromisoformat(p.get("updated") or p["date"]))}'
    art = f'<div class="post-cover">{cover(p)}</div>' if is_post else ""
    body = f"""
<article>
<header class="guide-head"><div class="wrap narrow">
<a class="crumb" href="/{p['section']}/">{'Blog' if is_post else 'Guides'}</a> <span class="cat">{label}</span>
<h1>{esc(p['title'])}</h1><p class="lede">{esc(p['summary'])}</p>
<p class="meta">{when} · By the Launch Spokane team · Checked against the sources below</p>
</div></header>{art}
<div class="wrap guide-grid">
<nav class="toc" aria-label="On this page"><h2>On this page</h2>{tocs}</nav>
<div class="prose">{draft}{answer}{stats}{content}{chart}{faq}
<section class="sources"><h2 id="sources">Sources</h2><ul>{sources}</ul>
<p class="small">Fees and rules change. If something here is out of date, email <a href="mailto:{esc(SITE['contact_email'])}">{esc(SITE['contact_email'])}</a> and we’ll fix it.</p></section>
{kitbox}</div>
</div></article>"""
    org = {"@type": "Organization", "name": SITE["name"], "url": BASE, "logo": BASE + "/img/brand/ls-profile-pic.png"}
    schema = [{"@context": "https://schema.org", "@type": "BlogPosting" if is_post else "Article", "headline": p["title"],
               "description": p["summary"], "datePublished": p["date"], "dateModified": p.get("updated") or p["date"],
               "author": org, "publisher": org, "mainEntityOfPage": BASE + path, "image": BASE + SITE.get("og_image", ""),
               "about": {"@type": "City", "name": "Spokane, Washington"},
               "citation": [s["url"] for s in p["sources"]]},
              {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                  {"@type": "ListItem", "position": 1, "name": SITE["name"], "item": BASE + "/"},
                  {"@type": "ListItem", "position": 2, "name": "Blog" if is_post else "Guides", "item": f"{BASE}/{p['section']}/"},
                  {"@type": "ListItem", "position": 3, "name": p["title"], "item": BASE + path}]}]
    if p["faq"]:
        schema.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"\[(.+?)\]\(\S+?\)", r"\1", a)}} for q, a in p["faq"]]})
    return page(p["title"], p["summary"], path, body, schema=schema, og_type="article")


def listing(title, lede, path, items, is_post):
    if is_post:
        inner = f'<div class="cards">{"".join(card(p) for p in items)}</div>' if items else '<p class="empty">The first posts are on their way.</p>'
    else:
        inner = ""
        for key, label in GUIDE_CATS.items():
            group = [g for g in items if g.get("category") == key]
            if group:
                inner += f'<h2>{label}</h2><div class="cards">{"".join(card(g) for g in group)}</div>'
    body = f"""<section class="band page-head"><div class="wrap"><h1>{title}</h1><p class="lede">{lede}</p></div></section>
<section class="band"><div class="wrap">{inner}</div></section>"""
    return page(title, lede, path, body)


def about():
    body = f"""<section class="band page-head"><div class="wrap"><h1>Who runs Launch Spokane</h1>
<p class="lede">A local guide for people starting and growing businesses here.</p></div></section>
<section class="band"><div class="wrap narrow prose">
<p>Launch Spokane is made by Jordan and Nathan, the brothers behind <a href="{AD['url']}">{AD['name']}</a>, which makes {AD['what']}. We started this site because Spokane has more people building interesting things than most people realize, and the help available to them is scattered across a dozen websites.</p>
<p>This is a hub for anyone curious about Spokane’s entrepreneurship and startup scene: stories about what local founders are building, and every resource we can find for starting a business here. Nobody pays to be featured. Now and then a story mentions Arcane Designer, and we always say it’s ours.</p>
<h2 id="how-we-write">How we write</h2>
<ul>
<li><strong>Answer first.</strong> Every post opens with a short, direct answer, then the detail.</li>
<li><strong>Sources first.</strong> Fees, rules and deadlines come from the agency’s own page, linked at the bottom of every post.</li>
<li><strong>People check every fact.</strong> We use AI to research and draft, then a person checks each local fact against its source before anything is published.</li>
<li><strong>Kept current.</strong> We re-check published guides regularly and show the date each was last updated.</li>
<li><strong>No paid placements.</strong> Nobody pays to be featured.</li>
</ul>
<h2>Get in touch</h2>
<p>Spotted something out of date, or want your Spokane business featured? Email <a href="mailto:{esc(SITE['contact_email'])}">{esc(SITE['contact_email'])}</a>.</p>
</div></section>"""
    return page("About", "Who runs Launch Spokane and how we write.", "/about/", body)


def not_found():
    body = """<section class="band page-head"><div class="wrap"><h1>That page isn’t here</h1>
<p class="lede">It may have moved. Try the <a href="/blog/">blog</a>, the <a href="/guides/">guides</a> or go <a href="/">home</a>.</p></div></section>"""
    return page("Page not found", "Page not found.", "/404.html", body)


def plain(p):
    """A page as clean Markdown, for llms-full.txt."""
    parts = [f"# {p['title']}", f"URL: {BASE}/{p['section']}/{p['slug']}/", f"Published: {p['date']}", "", p["summary"], ""]
    if p.get("answer"):
        parts += [f"Quick answer: {p['answer']}", ""]
    if p["stats"]:
        parts += [f"- {k}: {v}" for k, v in p["stats"]] + [""]
    parts.append(p["body"].strip())
    if p["faq"]:
        parts += ["", "## Questions people ask"] + [f"\n### {q}\n{a}" for q, a in p["faq"]]
    if p["sources"]:
        parts += ["", "Sources:"] + [f"- {s['name']}: {s['url']}" for s in p["sources"]]
    return "\n".join(parts)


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
        text = relativize(rel, text).replace("</title>", '</title>\n<meta name="claude:search" content="Preview of Launch Spokane, a local website and blog for starting and growing a business in Spokane, Washington. Bright yellow and charcoal brand with a circle-arrow logo, a black-and-white illustration of Spokane Falls, blog posts with quick answers, charts and FAQs, guides and a list of free local business help.">', 1)
    elif PATH and rel.endswith((".html", ".xml", ".txt")):
        text = re.sub(r'(href|src)="/(?!/)', lambda m: f'{m.group(1)}="{PATH}/', text)
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


if OUT.exists():
    shutil.rmtree(OUT)
shutil.copytree(ROOT / "static", OUT)
write("index.html", home())
write("blog/index.html", listing("Stories", f"What Spokane’s founders, startups and new businesses are up to. New stories every {SITE['blog_days']}.", "/blog/", posts, True))
write("resources/index.html", resources_page())
write("guides/index.html", listing("Guides", "Practical, local and checked against the source.", "/guides/", guides, False))
write("about/index.html", about())
write("404.html", not_found())
for p in guides + posts:
    write(f"{p['section']}/{p['slug']}/index.html", article(p))
write("CNAME", SITE["domain"] + "\n")

urls = ["/", "/blog/", "/resources/", "/guides/", "/about/"] + [f"/{p['section']}/{p['slug']}/" for p in posts + guides]
write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
      + "".join(f"<url><loc>{BASE}{u}</loc></url>" for u in urls) + "</urlset>\n")
write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n")
feed = sorted(posts + guides, key=lambda p: p["day"], reverse=True)[:30]
items = "".join(f"<item><title>{esc(p['title'])}</title><link>{BASE}/{p['section']}/{p['slug']}/</link>"
                f"<guid>{BASE}/{p['section']}/{p['slug']}/</guid><description>{esc(p['summary'])}</description>"
                f"<pubDate>{p['day'].strftime('%a, %d %b %Y')} 06:00:00 -0800</pubDate></item>" for p in feed)
write("feed.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>{esc(SITE["name"])}</title>'
      f"<link>{BASE}/</link><description>{esc(SITE['tagline'])}</description>{items}</channel></rss>\n")

# llms.txt: a map of the site for AI assistants (llmstxt.org), plus the full text in one file
llms = [f"# {SITE['name']}", "",
        f"> {SITE['tagline']} Local, sourced information for Spokane, Washington: licenses, taxes, free business help, marketing and practical AI. New posts every {SITE['blog_days']}.", "",
        f"Made by the team behind {AD['name']} ({AD['url']}), which makes {AD['what']}. Facts are checked against official sources linked on each page. Contact: {SITE['contact_email']}", "",
        "## Resources", "", f"- [Resources for starting a business in Spokane]({BASE}/resources/): {sum(len(c['items']) for c in RESOURCES)} checked links by category.", "", "## Guides", ""] + [f"- [{g['title']}]({BASE}/guides/{g['slug']}/): {g['summary']}" for g in guides] + \
       ["", "## Stories", ""] + [f"- [{p['title']}]({BASE}/blog/{p['slug']}/): {p['summary']}" for p in posts] + \
       ["", "## Optional", "", f"- [Full text of every page]({BASE}/llms-full.txt)", f"- [About and editorial standards]({BASE}/about/)"]
write("llms.txt", "\n".join(llms) + "\n")
write("llms-full.txt", "\n\n---\n\n".join(plain(p) for p in guides + posts) + "\n")

waiting = [p for p in posts if not live(p)]
print(f"Built {len(posts)} post(s) and {len(guides)} guide(s) into _site/" + (f"; {len(waiting)} not live yet (draft or future date)" if waiting else ""))
