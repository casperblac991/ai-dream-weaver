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
    "/snake-dream.html", "/flying-dream.html", "/falling-dream.html", "/water-dream.html",
    "/fire-dream.html", "/death-dream.html", "/teeth-dream.html",
    "/ibn-sirin-book.html", "/artimidoros-book.html",
    "/chester-beatty-papyrus.html", "/tatir-alam-al-nabulsi.html",
    "/freud-dreams.html", "/rem-sleep-dreams.html", "/lucid-dreaming.html",
    "/app/analyze.html", "/app/offers.html", "/app/cosmic-dictionary.html",
    "/app/lucid-lab.html", "/app/personality-test.html", "/app/global-map.html",
    "/free-dream-journal.html", "/dream-card.html", "/dream-image.html",
    "/app/community.html", "/reports/", "/app/contact.html",
]


def hreflang_alts(path):
    """Copy the page's own AR/EN/x-default alternate links, if present."""
    try:
        head = path.read_text(encoding="utf-8", errors="ignore")[:8000]
    except OSError:
        return ""
    alts = re.findall(
        r'<link[^>]+hreflang=["\'](ar|en|x-default)["\'][^>]*href=["\']([^"\']+)', head)
    # Sitemap alternates must be canonical URLs themselves: never emit
    # a www/http variant (301s to apex) or an off-site/query variant.
    cleaned = []
    for lang, href in alts:
        href = href.replace("https://www.aidreamweaver.store", BASE)
        href = href.replace("http://www.aidreamweaver.store", BASE)
        href = href.replace("http://aidreamweaver.store", BASE)
        if href.startswith(BASE + "/") and "?lang=" not in href:
            cleaned.append((lang, href))
    return "".join(
        f'<xhtml:link rel="alternate" hreflang="{lang}" href="{escape(href)}"/>'
        for lang, href in cleaned)


def is_noindex(path):
    try:
        head = path.read_text(encoding="utf-8", errors="ignore")[:8000].lower()
    except OSError:
        return True
    return "noindex" in head



def clean_summary(text):
    """Strip English 'Introduction' scaffolding from Arabic summaries."""
    s = str(text or "")
    s = re.sub(r"\s*/\s*Introduction\b", "", s)
    s = re.sub(r"Introduction\s+to\s+[A-Za-z][A-Za-z' ]*?(?=[\u0600-\u06ff])", "", s)
    s = re.sub(r"^\s*/?\s*Introduction\b\s*", "", s)
    s = re.sub(r"\bIntroduction\b\s*", "", s)
    s = re.sub(r"^\s*[/\-\u2013\u2014]\s*", "", s)
    s = re.sub(r"^مقدمة\s+العربية\s*:\s*", "", s)
    return re.sub(r"\s+", " ", s).strip()


def orphan_articles(root, known_urls):
    """Indexable blog/*.html missing from blog_index.json.

    The article bot workflow commits only blog/ + blog.html, so its
    blog_index.json/sitemap.xml edits never land and new articles were
    orphaned (live but unlisted and out of the sitemap: 2026-12-24/25).
    Recover them here so every sitemap/index rebuild includes them.
    Noindex archive duplicates stay excluded, as before."""
    orphans = []
    blog = root / "blog"
    if not blog.is_dir():
        return orphans
    for path in sorted(blog.glob("*.html")):
        if path.name == "index.html":
            continue  # redirect stub to /blog.html, never an article
        rel = "blog/" + path.name
        if rel in known_urls or is_noindex(path):
            continue
        head = path.read_text(encoding="utf-8", errors="ignore")[:8000]
        title_m = re.search(r"<title[^>]*>(.*?)</title>", head, re.I | re.S)
        title = re.sub(r"\s+", " ", title_m.group(1)).strip() if title_m else path.stem
        title = re.sub(r"\s*\|.*$", "", title).strip() or path.stem
        desc_m = re.search(r'name="description"[^>]*content="([^"]*)"', head)
        date_m = (re.search(r'article:published_time"[^>]*content="(20\d{2}-\d{2}-\d{2})', head)
                  or re.search(r"(20\d{2})(\d{2})(\d{2})", path.name))
        if date_m and len(date_m.groups()) == 3:
            date = f"{date_m.group(1)}-{date_m.group(2)}-{date_m.group(3)}"
        elif date_m:
            date = date_m.group(1)
        else:
            date = "2026-01-01"
        orphans.append({
            "title": title, "url": "/" + rel, "date": date,
            "category": "تفسير الأحلام",
            "summary": clean_summary(desc_m.group(1) if desc_m else ""),
            "lang": "ar" if re.search(r"[\u0600-\u06ff]", title) else "en",
        })
    orphans.sort(key=lambda a: a["date"], reverse=True)
    return orphans


def merged_index(root):
    """blog_index.json entries plus recovered orphan articles.

    Noindex archive duplicates are excluded from the displayed index
    (their files stay live for direct readers; blogs are never deleted),
    and summaries are cleaned of 'Introduction' scaffolding."""
    articles = json.loads((root / "blog_index.json").read_text(encoding="utf-8"))
    known = {unquote(a["url"]).lstrip("/") for a in articles}
    kept = []
    for art in articles:
        rel = unquote(art.get("url", "")).lstrip("/")
        path = root / rel
        if path.is_file() and is_noindex(path):
            continue
        art = dict(art)
        art["summary"] = clean_summary(art.get("summary", ""))
        kept.append(art)
    return orphan_articles(root, known) + kept


def main():
    entries, seen = [], set()
    for rel in KEY_PAGES:
        path = ROOT / ("index.html" if rel == "/" else
                       rel.lstrip("/") + "index.html" if rel.endswith("/")
                       else rel.lstrip("/"))
        if not path.exists() or is_noindex(path):
            print("skip key page:", rel)
            continue
        loc = BASE + rel
        seen.add(loc)
        alt = hreflang_alts(path)
        pri = "1.0" if rel == "/" else "0.9" if rel in ("/free-dream-journal.html", "/dream-card.html", "/dream-image.html") else "0.8" if rel.startswith("/app/") or rel == "/blog.html" else "0.7"
        entries.append(
            f"  <url><loc>{escape(loc)}</loc>{alt}"
            f"<changefreq>weekly</changefreq><priority>{pri}</priority></url>")

    articles = merged_index(ROOT)
    kept = excluded = 0
    for art in articles:
        rel = unquote(art["url"]).lstrip("/")
        path = ROOT / rel
        loc = BASE + quote(art["url"])
        if loc in seen or rel == "blog/index.html":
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
