import re
#!/usr/bin/env python3
"""Generate sitemap: root pages + articles/ (blog/ mirrors articles, excluded to avoid duplicates)."""
from pathlib import Path
from urllib.parse import quote
from xml.sax.saxutils import escape
ROOT=Path(__file__).resolve().parents[1]; BASE="https://aidreamweaver.store"
pages=[p for p in sorted(ROOT.glob("*.html")) if p.name!="404.html"]
# root copies of articles created 2026-12-17 live in templates/ originally; include templates root-level dream pages already in old sitemap via root glob if present
pages+=sorted((ROOT/"articles").glob("*.html"))
urls=[]
for p in pages:
    rel=p.relative_to(ROOT).as_posix()
    loc=BASE+"/" if rel=="index.html" else f"{BASE}/{quote(rel)}"
    urls.append(f"  <url><loc>{escape(loc)}</loc><changefreq>weekly</changefreq><priority>{'1.0' if rel=='index.html' else '0.7'}</priority></url>")
# keep legacy root article URLs from previous sitemap that exist live (templates copies)
old=(ROOT/"sitemap.xml").read_text() if (ROOT/"sitemap.xml").exists() else ""
for loc in re.findall(r"<loc>([^<]+)</loc>",old):
    if loc not in "".join(urls):
        urls.append(f"  <url><loc>{escape(loc)}</loc><changefreq>weekly</changefreq><priority>0.8</priority></url>")
out='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+"\n".join(urls)+"\n</urlset>\n"
(ROOT/"sitemap.xml").write_text(out); print(len(urls))
