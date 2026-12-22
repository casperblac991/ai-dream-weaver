#!/usr/bin/env python3
"""Generate sitemap.xml with quality, canonical, indexable pages only.

Included: the fixed key/tool pages below plus the articles displayed in
blog_index.json whose file exists and is NOT marked noindex.
Excluded: the noindex blog archive (blog/ holds ~1,750 archive files),
duplicates, redirect stubs (dictionary-*/), and anything not displayed.
Never re-add legacy URLs from the previous sitemap: that is what bloated
the sitemap to 1,192 discovered URLs in Search Console.
Articles are never deleted by this script; it only reads them.
"""
import json
import re
from html import escape
from pathlib import Path
from urllib.parse import quote, unquote

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://aidreamweaver.store"

KEY_PAGES = [
    "/", "/blog.html", "/about.html", "/faq.html", "/dream-symbols.html",
    "/privacy.html", "/terms.html", "/feed.html", "/dream-experience.html",
    "/ancient-egypt-dreams.html", "/babylonian-dreams.html",
    "/greek-dream-interpretation.html", "/islamic-dream-interpretation.html",
    "/ancient-china-taoism.html", "/ancient-india-upanishads.html",
    "/snake-dream.html", "/flying-dream.html", "/water-dream.html",
    "/fire-dream.html", "/death-dream.html", "/teeth-dream.html",
    "/ibn-sirin-book.html", "/artimidoros-book.html",
    "/chester-beatty-papyrus.html", "/tatir-alam-al-nabulsi.html",
    "/freud-dreams.html", "/rem-sleep-dreams.html", "/lucid-dreaming.html",
    "/app/analyze.html", "/app/offers.html", "/app/cosmic-dictionary.html",
    "/app/lucid-lab.html", "/app/personality-test.html", "/app/global-map.html",
]


def hreflang_alts(path):
    """Copy the page's own AR/EN/x-default alternate links, if present."""
    try:
        head = path.read_text(encoding="utf-8", errors="ignore")[:8000]
    except OSError:
        return ""
    alts = re.findall(
        r'<link[^>]+hreflang=["\'](ar|en|x-default)["\'][^>]*href=["\']([^"\']+)', head)
    return "".join(
        f'<xhtml:link rel="alternate" hreflang="{lang}" href="{escape(href)}"/>'
        for lang, href in alts)


def is_noindex(path):
    try:
        head = path.read_text(encoding="utf-8", errors="ignore")[:8000].lower()
    except OSError:
        return True
    return "noindex" in head


def main():
    entries, seen = [], set()
    for rel in KEY_PAGES:
        path = ROOT / ("index.html" if rel == "/" else rel.lstrip("/"))
        if not path.exists() or is_noindex(path):
            print("skip key page:", rel)
            continue
        loc = BASE + rel
        seen.add(loc)
        alt = hreflang_alts(path)
        if rel in ("/", "/blog.html") and not alt:
            p = "" if rel == "/" else "blog.html"
            alt = "".join(
                f'<xhtml:link rel="alternate" hreflang="{l}" href="{BASE}/{p}?lang={l}"/>'
                for l in ("ar", "en"))
            alt += f'<xhtml:link rel="alternate" hreflang="x-default" href="{loc}"/>'
        pri = "1.0" if rel == "/" else "0.8" if rel.startswith("/app/") or rel == "/blog.html" else "0.7"
        entries.append(
            f"  <url><loc>{escape(loc)}</loc>{alt}"
            f"<changefreq>weekly</changefreq><priority>{pri}</priority></url>")

    articles = json.loads((ROOT / "blog_index.json").read_text(encoding="utf-8"))
    kept = excluded = 0
    for art in articles:
        rel = unquote(art["url"]).lstrip("/")
        path = ROOT / rel
        loc = BASE + quote(art["url"])
        if loc in seen:
            continue
        if not path.exists() or is_noindex(path):
            excluded += 1  # noindex archive/duplicate: stays live for readers, out of sitemap
            continue
        seen.add(loc)
        kept += 1
        entries.append(
            f"  <url><loc>{escape(loc)}</loc>{hreflang_alts(path)}"
            f"<lastmod>{art['date']}</lastmod>"
            f"<changefreq>monthly</changefreq><priority>0.8</priority></url>")

    out = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
           'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
           + "\n".join(entries) + "\n</urlset>\n")
    (ROOT / "sitemap.xml").write_text(out, encoding="utf-8")
    print(f"sitemap: {len(entries)} URLs ({kept} articles kept, {excluded} noindex excluded)")


if __name__ == "__main__":
    main()
