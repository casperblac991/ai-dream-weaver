#!/usr/bin/env python3
"""Weaver -> Cloudflare Pages build: copy ONLY public static files to dist/.

Why: the repo root also contains internal files (weaver.db, exports/ email
CSVs, marketing_emails.txt, *.py bots, logs) that GitHub Pages hides via
_config.yml (Jekyll exclude). Cloudflare Pages has no such exclude, so
publishing the root as-is would expose them. This allowlist build is the
equivalent guard. Run by Pages as:  python3 cf_build.py   (output: dist)
"""
import json
import re
import shutil
import sys
from html import escape as _escape
from urllib.parse import quote as _quote, unquote as _unquote
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"

# Only these extensions are ever published.
ALLOWED_EXT = {
    ".html", ".css", ".js", ".json", ".xml", ".txt", ".pdf",
    ".jpg", ".jpeg", ".png", ".svg", ".ico", ".webp", ".gif",
    ".woff", ".woff2", ".ttf",
}
# Directories that are never published (internal code, data, agent skills).
BLOCKED_DIRS = {
    ".git", ".github", ".agents", ".openclaw_skills", "__pycache__",
    "automation", "exports", "logs", "n8n-workflows", "scripts",
    "services", "tools", "gitpilot", "investigate", "retro",
    "office-hours", "plan-ceo-review", "dist", "cf", "templates",
}
# Individual files that must never be published even though the extension
# is allowed (contact lists, hosting configs of other platforms).
BLOCKED_FILES = {
    "marketing_emails.txt", "requirements.txt", "runtime.txt",
    "render.txt", "vercel.json", ".env", "secrets.json", "Secrets.json",
    "credentials.json", "id_rsa", "id_ed25519",
}
# File names that look like secrets/exports are never published.
BLOCKED_NAME_PARTS = ("secret", "credential", "marketing_emails", ".env")
# Anything with these extensions reaching dist/ is a build failure.
FORBIDDEN_EXT = {".py", ".pyc", ".db", ".sqlite", ".sqlite3", ".log",
                 ".csv", ".md", ".yml", ".yaml", ".sh", ".patch", ".toml",
                 ".tmpl", ".env", ".pem", ".key"}

MAX_FILES = 19000            # Pages Free limit is 20,000 files/site
MAX_FILE_BYTES = 24 * 1024 * 1024  # Pages limit is 25 MiB/file


# Header QA 2026-12-28 (weaver-header-20261228): one shared fix for every
# published page instead of patching pages one by one. The EN nav (12 links
# + auth + logo + language + CTA, ~2,100px) wrapped into 3-4 sticky rows at
# desktop widths and hard-clipped labels ("Cosmic Dictionar...") on phones,
# with the fade on the wrong edge in LTR. Now, by design: row 1 = logo +
# language + CTA, row 2 = links in ONE nowrap row (fully visible where they
# fit, swipeable with an inline-end fade + chevron where they do not); a
# single row only at >=1700px where everything genuinely fits. Same compact
# treatment for the analyze-page nav (its language button went full-width
# on coarse-pointer widths) and the blog topbar. Phone rules kept: compact
# sticky CTA, bottom/scroll padding so fixed bars never hide buttons, and
# compact nav for touch widths up to 1200px (desktop-like CSS width).
PHONE_CSS = """<style id="weaver-header-20261228">
/* --- shared nav (home + every .nav-links page), all widths --- */
nav:has(>.nav-links){flex-wrap:wrap!important;row-gap:.3rem!important;padding:.55rem 1rem!important;gap:.3rem .6rem!important}
nav:has(>.nav-links) .logo{flex:none;margin-inline-end:auto;font-size:1.2rem!important}
nav:has(>.nav-links) .lang-btns{flex:none;flex-wrap:nowrap}
nav:has(>.nav-links) .nav-cta{flex:none;white-space:nowrap;padding:.4rem .85rem!important}
nav:has(>.nav-links) .nav-links{order:3;flex-basis:100%;flex-wrap:nowrap!important;overflow-x:auto;overflow-y:hidden;-webkit-overflow-scrolling:touch;scrollbar-width:thin;padding-bottom:.25rem;gap:.55rem!important}
nav:has(>.nav-links) .nav-links a{white-space:nowrap;flex:none;font-size:.82rem!important;padding:.3rem .1rem}
nav:has(>.nav-links) .auth-buttons{flex:none;flex-wrap:nowrap;margin:0}
nav:has(>.nav-links) .btn-login,nav:has(>.nav-links) .btn-signup{white-space:nowrap;padding:.3rem .7rem!important;font-size:.8rem!important}
/* scroll affordance on the inline-END edge, correct in both directions */
html[dir="ltr"] nav:has(>.nav-links) .nav-links.wv-scrollable{mask-image:linear-gradient(to right,#000 calc(100% - 34px),transparent);-webkit-mask-image:linear-gradient(to right,#000 calc(100% - 34px),transparent)}
html[dir="rtl"] nav:has(>.nav-links) .nav-links.wv-scrollable{mask-image:linear-gradient(to left,#000 calc(100% - 34px),transparent);-webkit-mask-image:linear-gradient(to left,#000 calc(100% - 34px),transparent)}
nav:has(>.nav-links) .nav-links.wv-scrollable::after{content:'';position:sticky;inset-inline-end:24px;flex:none;align-self:center;width:9px;height:9px;border-top:3px solid #ffd166;border-right:3px solid #ffd166;filter:drop-shadow(0 0 3px #050210);transform:rotate(45deg);margin-inline:.2rem}
html[dir="rtl"] nav:has(>.nav-links) .nav-links.wv-scrollable::after{transform:rotate(-135deg)}
/* single row only where logo+links+language+CTA genuinely fit */
@media(min-width:1700px){
 nav:has(>.nav-links){flex-wrap:nowrap!important}
 nav:has(>.nav-links) .logo{margin-inline-end:0}
 nav:has(>.nav-links) .nav-links{order:0;flex:1 1 auto;flex-basis:auto;min-width:0}
}
/* --- analyze-page nav: logo + link row + language button --- */
/* language toggle sits on the logo row (HEADER_JS reparents it out of
   the scrolling link row, where it floated orphaned at the row start) */
nav:has(>#langToggle){display:flex;flex-wrap:wrap!important;align-items:center;gap:.3rem .6rem!important;padding:.55rem 1rem!important}
nav:has(>#langToggle) .logo{flex:none;white-space:nowrap;margin-inline-end:auto}
nav:has(>#langToggle) #langToggle{flex:none;align-self:center;width:auto!important;display:inline-block!important;margin:0!important;padding:.4rem .9rem!important;white-space:nowrap;font-size:.85rem!important}
nav:has(>#langToggle)>div{display:flex;align-items:center;order:3;flex-basis:100%;min-width:0;overflow-x:auto;overflow-y:hidden;-webkit-overflow-scrolling:touch;scrollbar-width:thin;padding-bottom:.2rem}
nav:has(>#langToggle)>div a{white-space:nowrap;flex:none;margin-inline-end:.85rem!important}
html[dir="ltr"] nav:has(>#langToggle)>div.wv-scrollable{mask-image:linear-gradient(to right,#000 calc(100% - 30px),transparent);-webkit-mask-image:linear-gradient(to right,#000 calc(100% - 30px),transparent)}
html[dir="rtl"] nav:has(>#langToggle)>div.wv-scrollable{mask-image:linear-gradient(to left,#000 calc(100% - 30px),transparent);-webkit-mask-image:linear-gradient(to left,#000 calc(100% - 30px),transparent)}
/* one anchor offset only (scroll-margin + scroll-padding stacked to a
   420px gap on phones); overflow-x:clip keeps sticky nav working */
html{scroll-padding-top:0!important}
[id]{scroll-margin-top:104px}
body{overflow-x:clip!important}
/* --- blog topbar --- */
.wv-topbar .wv-logo,.wv-topbar #langToggle{flex:none;white-space:nowrap}
.wv-topbar #langToggle{padding:.4rem .9rem!important;font-size:.85rem!important;margin:0!important;width:auto!important}
.wv-topbar nav a{flex:none}
/* --- phone / coarse-pointer widths --- */
@media(max-width:900px),(max-width:1200px) and (pointer:coarse),(max-width:1200px) and (hover:none){
 nav:has(>.nav-links){padding:.45rem .7rem!important}
 nav:has(>.nav-links) .logo{font-size:1.05rem!important}
 nav:has(>.nav-links) .nav-links{scrollbar-width:none;padding-bottom:.15rem}
 nav:has(>.nav-links) .nav-links::-webkit-scrollbar{display:none}
 nav:has(>.nav-links) .nav-links a{font-size:.8rem!important;padding:.3rem .15rem}
 /* analyze header scrolls away on phones instead of bloating sticky */
 nav:has(>#langToggle){padding:.45rem .7rem!important}
 nav:has(>#langToggle)>div{scrollbar-width:none}
 nav:has(>#langToggle)>div::-webkit-scrollbar{display:none}
 [id]{scroll-margin-top:96px}
 .wv-topbar{padding:.55rem .7rem!important;gap:.4rem!important}
 .wv-topbar nav{flex-wrap:nowrap!important;overflow-x:auto;overflow-y:hidden;max-width:100%;scrollbar-width:none;padding-bottom:.15rem}
 .wv-topbar nav::-webkit-scrollbar{display:none}
 .wv-topbar nav a{padding:.35rem .7rem!important;font-size:.85rem!important;flex:none}
 html{scroll-padding-bottom:150px}
}
@media(max-width:768px){
 nav:has(>.nav-links) .nav-cta{display:none!important}
 .hero{padding-top:1.4rem!important}
 body{padding-bottom:calc(132px + env(safe-area-inset-bottom))!important}
 .sticky-mobile-cta{inset-inline-start:12px!important;inset-inline-end:12px!important;bottom:calc(10px + env(safe-area-inset-bottom))!important;padding:.68rem .6rem!important;font-size:.9rem!important;line-height:1.25!important;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
}
</style>"""

# Marks a header link row .wv-scrollable only when it truly overflows, so
# the fade + chevron affordance never appears on a row that already fits
# (and never fades a fully-visible last label). Re-checked on resize and
# on language switch (EN labels are longer than AR ones).
HEADER_JS = """<script id="weaver-header-js-20261228">
(function(){function mark(){var rows=document.querySelectorAll('.nav-links');var lt=document.getElementById('langToggle');
if(lt&&lt.parentElement&&lt.parentElement.tagName==='DIV'&&lt.closest('nav')){var _nav=lt.closest('nav');_nav.appendChild(lt);}if(lt&&lt.parentElement&&lt.parentElement.tagName==='NAV'){var _row=lt.parentElement.querySelector('div');if(_row)rows=[].concat([].slice.call(rows),[_row]);}
rows.forEach(function(r){r.classList.toggle('wv-scrollable',r.scrollWidth>r.clientWidth+4);});}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',mark);else mark();
window.addEventListener('resize',mark);
new MutationObserver(function(){setTimeout(mark,60);}).observe(document.documentElement,{attributes:true,attributeFilter:['lang','dir']});})();
</script>"""

# Indexing hygiene (2026-12-25 audit): internal links must point at the
# canonical URL directly, not at a redirect or a ?v= duplicate variant.
# Applied to every published page at build time so the ~1,800-file blog
# archive and future bot articles are fixed without editing each file.
_APP_PAGES = ("analyze|community|lucid-lab|cosmic-dictionary|global-map|"
              "personality-test|offers|login|register|dashboard|"
              "dream-interpreter|explore")
# Private/auth/thin app routes: crawlable (robots.txt no longer blocks
# them) but noindex, so they cannot be indexed URL-only.
_PRIVATE_NOINDEX = {
    "app/login.html", "app/register.html", "app/dashboard.html",
    "app/history.html", "app/profile.html", "app/search.html",
    "app/stats.html", "app/trending.html", "app/index.html",
}


def _encode_canonical(match):
    pre, path, post = match.group(1), match.group(2), match.group(3)
    path = _quote(path, safe="/%:@&=~+$,;'#?")
    return pre + "https://aidreamweaver.store" + path + post


def normalize_internal_links(text, rel_posix):
    text = text.replace("https://www.aidreamweaver.store",
                        "https://aidreamweaver.store")
    text = text.replace("http://www.aidreamweaver.store",
                        "https://aidreamweaver.store")
    text = text.replace("http://aidreamweaver.store",
                        "https://aidreamweaver.store")
    # Legacy free-journal location 301s to the root canonical.
    text = re.sub(r'(href\s*=\s*["\'])(?:https://aidreamweaver\.store)?/app/free-dream-journal(?:\.html)?(?=["\'#?])',
                  r"\1/free-dream-journal.html", text)
    # Directory/trailing-slash forms 301 (or meta-refresh via alias
    # stubs) to the .html canonical; link the canonical directly.
    text = re.sub(r'(href\s*=\s*["\'])(?:https://aidreamweaver\.store)?/blog/([^"\'/]+)/(?=["\'#?])',
                  r"\1/blog/\2.html", text)
    text = re.sub(r'(href\s*=\s*["\'])(?:https://aidreamweaver\.store)?/(?:blog|articles)/?(?=["\'#?])',
                  r"\1/blog.html", text)
    text = re.sub(r'(href\s*=\s*["\'])(?:https://aidreamweaver\.store)?/app/(?=["\'#?])',
                  r"\1/", text)
    # Extensionless app links 301 to .html; link the canonical directly.
    text = re.sub(r'(href\s*=\s*["\'])((?:https://aidreamweaver\.store)?/app/(?:'
                  + _APP_PAGES + r'))(?=["\'#?])', r"\1\2.html", text)
    # Extensionless root links that 404 (/blog, /faq, /privacy, /terms).
    text = re.sub(r'(href\s*=\s*["\'])(?:https://aidreamweaver\.store)?/(blog|faq|privacy|terms|about|feed|free-dream-journal)(?=["\'#?])',
                  r"\1/\2.html", text)
    # Homepage canonical is /, not /index.html.
    text = re.sub(r'(href\s*=\s*["\'])(?:https://aidreamweaver\.store)?/index\.html(?=["\'#?])',
                  r"\1/", text)
    text = re.sub(r'(href\s*=\s*["\'])(?:\.\./|\./)index\.html(?=["\'#?])',
                  r"\1/", text)
    if "/" not in rel_posix:  # bare index.html on a root page is the homepage
        text = re.sub(r'(href\s*=\s*["\'])index\.html(?=["\'#?])', r"\1/", text)
    # Drop cache-bust ?v= from page links (duplicate URL variants);
    # asset ?v= on css/js/icons is intentional and untouched.
    def _drop_v(m):
        quote_ch, base, query = m.group(1), m.group(2), m.group(3)
        params = [p for p in query.split("&") if p and not p.startswith("v=")]
        return quote_ch + base + (("?" + "&".join(params)) if params else "")
    text = re.sub(r'(href\s*=\s*["\'])([^"\']*\.html)\?([^"\']*)', _drop_v, text)
    # Language lives in storage/JS (weaver_lang), not in internal URLs:
    # ?lang= variants are duplicate/alternate URLs in Search Console.
    # Strip lang= from internal page links (UTM/other params preserved;
    # direct ?lang=en landings still work, pages store then clean it),
    # and drop hreflang alternates that point at a ?lang= variant --
    # one canonical URL per page, no fake English self-canonical.
    def _drop_lang(m):
        quote_ch, base, query = m.group(1), m.group(2), m.group(3)
        params = [x for x in query.split("&")
                  if x and not x.startswith("lang=")]
        return quote_ch + base + (("?" + "&".join(params)) if params else "")
    # hreflang removal first, or stripping lang= would leave en/ar/
    # x-default alternates all pointing at the same canonical URL.
    text = re.sub(
        r'<link[^>]+hreflang=["\'][^"\']*["\'][^>]*>',
        lambda m: "" if "?lang=" in m.group(0) or "&lang=" in m.group(0)
        else m.group(0), text, flags=re.I)
    text = re.sub(
        r'(href\s*=\s*["\'])((?:https://aidreamweaver\.store)?'
        r'/(?:[^"\'?#]*\.html|[^"\'?#]*/)?)\?([^"\']*)',
        _drop_lang, text)
    # Canonical/og:url must match the percent-encoded sitemap URL exactly.
    text = re.sub(r'(<link[^>]+rel=["\']canonical["\'][^>]*href=["\'])'
                  r'https://aidreamweaver\.store([^"\']*)(["\'])',
                  _encode_canonical, text, flags=re.I)
    text = re.sub(r'(<link[^>]+href=["\'])https://aidreamweaver\.store([^"\']*)'
                  r'(["\'][^>]*rel=["\']canonical["\'])',
                  _encode_canonical, text, flags=re.I)
    text = re.sub(r'(<meta[^>]+property=["\']og:url["\'][^>]*content=["\'])'
                  r'https://aidreamweaver\.store([^"\']*)(["\'])',
                  _encode_canonical, text, flags=re.I)
    if rel_posix in _PRIVATE_NOINDEX and 'name="robots"' not in text \
            and "name='robots'" not in text and "</head>" in text:
        text = text.replace(
            "</head>",
            '<meta name="robots" content="noindex,follow"></head>', 1)
    return text


def refresh_index_and_sitemap(dist: Path) -> None:
    """Regenerate dist sitemap + blog index from the real inventory.

    The bot workflow commits only blog/ + blog.html, so committed
    blog_index.json/sitemap.xml go stale and new articles are orphaned.
    Rebuilding at deploy time (orphans recovered, noindex excluded)
    keeps both current; blog.html's crawlable noscript list is rebuilt
    from the same indexable set."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "generate_sitemap", ROOT / "scripts" / "generate_sitemap.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    merged = mod.merged_index(ROOT)
    (dist / "blog_index.json").write_text(
        json.dumps(merged, ensure_ascii=False, indent=1), encoding="utf-8")
    mod.main()  # writes ROOT/sitemap.xml from the same merged index
    shutil.copy2(ROOT / "sitemap.xml", dist / "sitemap.xml")
    items = []
    for art in merged:
        rel = _unquote(art["url"]).lstrip("/")
        page = dist / rel
        if not page.is_file():
            continue
        head = page.read_text(encoding="utf-8", errors="ignore")[:8000].lower()
        if "noindex" in head:
            continue
        items.append('<li><a href="%s">%s</a></li>' % (
            _escape(_quote(art["url"])), _escape(art["title"])))
    blog_page = dist / "blog.html"
    if blog_page.is_file() and items:
        text = blog_page.read_text(encoding="utf-8", errors="ignore")
        block = ("<!-- weaver-static-index: crawlable links to indexable "
                 "articles (JS list above renders the same set) -->\n"
                 "<noscript><nav aria-label=\"Articles\"><ul>"
                 + "".join(items) + "</ul></nav></noscript>")
        new, n = re.subn(r"<!-- weaver-static-index.*?-->\s*<noscript>.*?</noscript>",
                         block, text, count=1, flags=re.S)
        if n:
            blog_page.write_text(new, encoding="utf-8")
    print(f"index/sitemap refreshed: {len(merged)} index entries, "
          f"{len(items)} crawlable article links")


def apply_phone_fix(dist: Path) -> int:
    changed = 0
    for page in dist.rglob("*.html"):
        text = page.read_text(encoding="utf-8", errors="ignore")
        new = normalize_internal_links(text, page.relative_to(dist).as_posix())
        # Cache-bust the assistant so phones pick up its new positioning.
        new = new.replace("customer-assistant.js?v=20261221",
                          "customer-assistant.js?v=20261224p")
        new = new.replace("customer-assistant.js?v=20261222f",
                          "customer-assistant.js?v=20261224p")
        if "weaver-header-20261228" not in new and "</head>" in new:
            new = new.replace("</head>", PHONE_CSS + "</head>", 1)
        if "weaver-header-js-20261228" not in new and "</body>" in new:
            new = new.replace("</body>", HEADER_JS + "</body>", 1)
        if new != text:
            page.write_text(new, encoding="utf-8")
            changed += 1
    return changed


def main() -> int:
    if DIST.exists():
        shutil.rmtree(DIST)
    copied = 0
    for src in ROOT.rglob("*"):
        if not src.is_file():
            continue
        rel = src.relative_to(ROOT)
        if any(part in BLOCKED_DIRS or part.startswith(".")
               for part in rel.parts[:-1]):
            continue
        if src.is_symlink():
            continue
        if src.name.startswith(".") or src.name in BLOCKED_FILES:
            continue
        if any(part in src.name.lower() for part in BLOCKED_NAME_PARTS):
            continue
        if rel.parts[0] == "app":
            # Static app pages only: app/*.html and app/*/index.html,
            # plus the offers page assets app/css/*.css, app/js/*.js
            # (linked live but 404ed while unpublished, 2026-12-31).
            # app/*.py, app/templates/ (raw Jinja), app/*.db never publish.
            _asset = (len(rel.parts) == 3 and rel.parts[1] in ("css", "js")
                      and src.suffix.lower() in (".css", ".js"))
            if (src.suffix.lower() != ".html" and not _asset) \
                    or "templates" in rel.parts:
                continue
        elif src.suffix.lower() not in ALLOWED_EXT:
            continue
        if src.stat().st_size > MAX_FILE_BYTES:
            print(f"FAIL: {rel} exceeds 24 MiB Pages asset limit")
            return 1
        dst = DIST / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        copied += 1

    # Cloudflare Pages config files live in cf/ in the repo, root of dist/.
    for name in ("_headers", "_redirects"):
        cfg = ROOT / "cf" / name
        if cfg.is_file():
            shutil.copy2(cfg, DIST / name)
            copied += 1

    # Guards: nothing internal leaked, essentials present.
    leaked = [str(p.relative_to(DIST)) for p in DIST.rglob("*")
              if p.is_file() and p.suffix.lower() in FORBIDDEN_EXT]
    if leaked:
        print("FAIL: internal files leaked into dist/:", leaked[:20])
        return 1
    for blocked in ("templates", "exports"):
        if (DIST / blocked).exists():
            print(f"FAIL: internal directory leaked into dist/: {blocked}/")
            return 1
    app_leaks = [str(p.relative_to(DIST)) for p in (DIST / "app").rglob("*")
                 if p.is_file() and (
                     (p.suffix.lower() != ".html" and not (
                         len(p.relative_to(DIST).parts) == 3
                         and p.relative_to(DIST).parts[1] in ("css", "js")
                         and p.suffix.lower() in (".css", ".js")))
                     or "templates" in p.relative_to(DIST).parts)] \
        if (DIST / "app").exists() else []
    if app_leaks:
        print("FAIL: non-HTML/template files leaked into dist/app/:", app_leaks[:20])
        return 1
    secret_files = [str(p.relative_to(DIST)) for p in DIST.rglob("*")
                    if p.is_file() and (p.name in BLOCKED_FILES
                                        or any(part in p.name.lower()
                                               for part in BLOCKED_NAME_PARTS))]
    if secret_files:
        print("FAIL: secret/export files leaked into dist/:", secret_files[:20])
        return 1
    for p in DIST.rglob("*"):
        if p.is_file() and p.suffix.lower() in {".html", ".js", ".json", ".txt", ".xml"}:
            text = p.read_text(encoding="utf-8", errors="ignore")
            if "PRIVATE KEY-----" in text:
                print(f"FAIL: private-key material in dist/{p.relative_to(DIST)}")
                return 1
    for required in ("index.html", "404.html", "robots.txt", "sitemap.xml",
                     "app/analyze.html", "app/profile.html",
                     "3afde1708dfb8afcf51b373d8a62d2b9.txt"):
        if not (DIST / required).is_file():
            print(f"FAIL: required file missing from dist/: {required}")
            return 1
    if "G-0KEHTRWRYB" not in (DIST / "index.html").read_text(
            encoding="utf-8", errors="ignore"):
        print("FAIL: GA4 id G-0KEHTRWRYB not found in dist/index.html")
        return 1
    if copied > MAX_FILES:
        print(f"FAIL: {copied} files exceeds safe limit {MAX_FILES}")
        return 1
    # Legacy /blog/<slug>/ alias stubs: generate_static_aliases.py
    # created them for the old archive, but the article bot never
    # reruns it, so new articles 404ed in directory form. Generate
    # any missing stub at build time (meta-refresh + canonical to
    # the .html URL in the sitemap; never an article itself).
    stubs = 0
    for art in (DIST / "blog").glob("*.html"):
        if art.name == "index.html":
            continue
        stub = DIST / "blog" / art.stem / "index.html"
        if stub.exists():
            continue
        stub.parent.mkdir(parents=True, exist_ok=True)
        target = "/blog/" + art.name
        stub.write_text(
            '<!doctype html><html lang="ar" dir="rtl"><head>'
            '<meta charset="utf-8"><meta name="robots" content="noindex">'
            f'<link rel="canonical" href="https://aidreamweaver.store{_quote(target)}">'
            f'<title>{_escape(art.stem)}</title>'
            f'<meta http-equiv="refresh" content="0;url={_escape(_quote(target))}">'
            f'<script>location.replace({_quote(target)!r});</script></head>'
            f'<body><a href="{_escape(_quote(target))}">فتح الصفحة</a></body></html>\n',
            encoding="utf-8")
        stubs += 1
    print(f"blog alias stubs generated: {stubs}")
    try:
        refresh_index_and_sitemap(DIST)
    except Exception as exc:  # never take the site down over the sitemap
        print(f"WARN: index/sitemap refresh failed: {exc}")
    fixed = apply_phone_fix(DIST)
    print(f"OK: dist/ ready with {copied} public files, phone fix on {fixed} pages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
