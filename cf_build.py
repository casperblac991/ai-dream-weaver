#!/usr/bin/env python3
"""Weaver -> Cloudflare Pages build: copy ONLY public static files to dist/.

Why: the repo root also contains internal files (weaver.db, exports/ email
CSVs, marketing_emails.txt, *.py bots, logs) that GitHub Pages hides via
_config.yml (Jekyll exclude). Cloudflare Pages has no such exclude, so
publishing the root as-is would expose them. This allowlist build is the
equivalent guard. Run by Pages as:  python3 cf_build.py   (output: dist)
"""
import shutil
import sys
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
            # Static app pages only: app/*.html and app/*/index.html.
            # app/*.py, app/templates/ (raw Jinja), app/*.db never publish.
            if src.suffix.lower() != ".html" or "templates" in rel.parts:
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
                 if p.is_file() and (p.suffix.lower() != ".html"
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
    print(f"OK: dist/ ready with {copied} public files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
