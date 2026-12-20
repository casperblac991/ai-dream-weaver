#!/usr/bin/env python3
"""Apply Weaver unified article template to ALL articles (never deletes).
Idempotent: injects shared CSS/JS enhancer + truthful static meta
(canonical/author/OG/published date) into articles/, blog/, templates/,
reports/ and root article pages. blog/ mirrors articles/: those duplicates
get canonical -> /articles/<same file> and noindex,follow (content/URL kept).
Date comes only from existing meta/JSON-LD/<time>/filename; time is never
invented. Run from repo root: python3 scripts/apply_article_template.py
"""
import re
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://aidreamweaver.store"
DIRS = ["articles", "blog", "templates", "reports"]
ROOT_ARTICLES = ["falling-dream.html","flying-dream.html","water-dream.html","fire-dream.html",
 "death-dream.html","teeth-dream.html","snake-dream.html","ibn-sirin-book.html","artimidoros-book.html",
 "chester-beatty-papyrus.html","freud-dreams.html","rem-sleep-dreams.html","lucid-dreaming.html",
 "dream-symbols.html","dream-experience.html","ancient-egypt-dreams.html","babylonian-dreams.html",
 "greek-dream-interpretation.html","islamic-dream-interpretation.html","ancient-china-taoism.html",
 "ancient-india-upanishads.html","tatir-alam-al-nabulsi.html"]

def truthful_date(name, html):
    m = re.search(r'article:published_time"[^>]*content="([^"]+)"', html) or \
        re.search(r'"datePublished"\s*:\s*"([^"]+)"', html) or \
        re.search(r'<time[^>]+datetime="([^"]+)"', html)
    if m: return m.group(1).strip()
    m = re.search(r'(20\d{2})-?(\d{2})-?(\d{2})', name)
    return f"{m.group(1)}-{m.group(2)}-{m.group(3)}" if m else ""

def transform(rel, html, article_names):
    if "article-template.js" in html: return html, False
    if "<html" not in html.lower(): return html, False
    name = rel.rsplit("/", 1)[-1]
    is_blog_dup = rel.startswith("blog/") and name in article_names
    canonical = f"{BASE}/articles/{quote(name)}" if is_blog_dup else f"{BASE}/{quote(rel)}"
    date = truthful_date(name, html)
    title_m = re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S)
    title = re.sub(r"\s+", " ", title_m.group(1)).strip() if title_m else "Weaver"
    desc_m = re.search(r'name="description"[^>]*content="([^"]*)"', html)
    desc = desc_m.group(1) if desc_m else ""
    def esc(s): return s.replace('"', "&quot;")
    head = ['<link rel="stylesheet" href="/css/article-template.css">']
    if 'rel="canonical"' not in html: head.append(f'<link rel="canonical" href="{canonical}">')
    if 'name="author"' not in html: head.append('<meta name="author" content="Weaver NEO MindWeave">')
    if is_blog_dup and 'name="robots"' not in html: head.append('<meta name="robots" content="noindex,follow">')
    if 'property="og:title"' not in html: head.append(f'<meta property="og:title" content="{esc(title)}">')
    if 'property="og:type"' not in html: head.append('<meta property="og:type" content="article">')
    if 'property="og:url"' not in html: head.append(f'<meta property="og:url" content="{canonical}">')
    if 'property="og:image"' not in html: head.append(f'<meta property="og:image" content="{BASE}/og-image.jpg">')
    if desc and 'property="og:description"' not in html: head.append(f'<meta property="og:description" content="{esc(desc)}">')
    if date and "article:published_time" not in html: head.append(f'<meta property="article:published_time" content="{date}">')
    snippet = "\n<!-- Weaver unified article template v1 -->\n" + "\n".join(head) + "\n"
    html = re.sub(r"</head>", snippet + "</head>", html, count=1, flags=re.I) if "</head>" in html.lower() else snippet + html
    script = '<script src="/js/article-template.js" defer></script>\n'
    html = re.sub(r"</body>", script + "</body>", html, count=1, flags=re.I) if "</body>" in html.lower() else html + script
    return html, True

def main():
    article_names = {p.name for p in (ROOT / "articles").glob("*.html")}
    changed = total = 0
    paths = [p for d in DIRS for p in sorted((ROOT / d).glob("*.html"))]
    paths += [ROOT / n for n in ROOT_ARTICLES if (ROOT / n).exists()]
    for p in paths:
        total += 1
        rel = p.relative_to(ROOT).as_posix()
        html = p.read_text(encoding="utf-8", errors="ignore")
        new, did = transform(rel, html, article_names)
        if did: p.write_text(new, encoding="utf-8"); changed += 1
    print(f"articles scanned={total} updated={changed} deleted=0")

if __name__ == "__main__":
    main()
