#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Weaver Auto System - نظام الأتمتة الشامل (نسخة مستقرة)
"""

import os
import sys
import random
import requests
import schedule
import time
from datetime import datetime, date
from pathlib import Path
from urllib.parse import quote as _quote

sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from app.database import init_db
    from app.models import save_blog_post, log_marketing, reset_daily_dreams, get_platform_stats
    DB_AVAILABLE = True
except ImportError:
    DB_AVAILABLE = False
    print("⚠️ قاعدة البيانات غير متاحة")

GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_TOKEN", "")
TELEGRAM_CHANNEL_ID = os.environ.get("TELEGRAM_CHANNEL_ID", "")
SITE_URL = "https://aidreamweaver.store"

BLOG_TOPICS = [
    {"title": "الإمام ابن سيرين وفن تفسير الأحلام", "cat": "التراث الإسلامي", "tags": "ابن سيرين,تفسير"},
    {"title": "رؤية النبي ﷺ في المنام", "cat": "التراث الإسلامي", "tags": "النبي,رؤيا"},
    {"title": "الثعبان في المنام", "cat": "رموز الأحلام", "tags": "ثعبان,رموز"},
    {"title": "رؤية الماء الصافي في المنام", "cat": "رموز الأحلام", "tags": "ماء,رموز"},
    {"title": "الطيران في المنام ودلالاته", "cat": "رموز الأحلام", "tags": "طيران,حرية"},
    {"title": "رؤية البحر الهائج في المنام", "cat": "رموز الأحلام", "tags": "بحر,رموز"},
    {"title": "السقوط من مكان مرتفع في المنام", "cat": "رموز الأحلام", "tags": "سقوط,قلق"},
    {"title": "رؤية الأسنان تسقط في المنام", "cat": "رموز الأحلام", "tags": "أسنان,رموز"},
    {"title": "رؤية المطر الغزير في المنام", "cat": "رموز الأحلام", "tags": "مطر,خير"},
    {"title": "رؤية النار في المنام ودلالاتها", "cat": "رموز الأحلام", "tags": "نار,رموز"},
    {"title": "رؤية القطط في المنام", "cat": "رموز الأحلام", "tags": "قطط,حيوانات"},
    {"title": "رؤية الكلاب في المنام", "cat": "رموز الأحلام", "tags": "كلاب,حيوانات"},
    {"title": "رؤية الزواج في المنام", "cat": "رموز الأحلام", "tags": "زواج,رموز"},
    {"title": "رؤية الحمل في المنام", "cat": "رموز الأحلام", "tags": "حمل,رموز"},
    {"title": "رؤية المال والذهب في المنام", "cat": "رموز الأحلام", "tags": "مال,ذهب"},
    {"title": "رؤية البيت الجديد في المنام", "cat": "رموز الأحلام", "tags": "بيت,رموز"},
    {"title": "رؤية السيارة في المنام", "cat": "رموز الأحلام", "tags": "سيارة,سفر"},
    {"title": "رؤية الشعر الطويل في المنام", "cat": "رموز الأحلام", "tags": "شعر,رموز"},
    {"title": "رؤية الدم في المنام ودلالاته", "cat": "رموز الأحلام", "tags": "دم,رموز"},
    {"title": "رؤية القمر والنجوم في المنام", "cat": "رموز الأحلام", "tags": "قمر,نجوم"},
    {"title": "رؤية الأشجار والحدائق في المنام", "cat": "رموز الأحلام", "tags": "أشجار,طبيعة"},
    {"title": "رؤية الطيور في المنام", "cat": "رموز الأحلام", "tags": "طيور,حرية"},
    {"title": "رؤية الأسماك في المنام", "cat": "رموز الأحلام", "tags": "سمك,رزق"},
    {"title": "رؤية الامتحان في المنام", "cat": "رموز الأحلام", "tags": "امتحان,قلق"},
    {"title": "رؤية الموتى يتكلمون في المنام", "cat": "رموز الأحلام", "tags": "موتى,رسائل"},
]

def _topic_slug(title):
    return title.replace(" ", "-").replace("،", "").replace("؟", "")[:50]

def _topic_already_published(title):
    """True if any blog file for this topic exists (any date). Prevents the
    random-choice generator republishing the same 3 topics daily."""
    blog_dir = Path(__file__).parent.parent / "blog"
    slug = _topic_slug(title)
    return blog_dir.is_dir() and any(blog_dir.glob(slug + "-*.html"))

MARKETING_TOPICS = ["فسّر حلمك بالذكاء الاصطناعي", "جرّب تفسير الأحلام مجاناً"]

def generate_with_groq(prompt, system="", max_tokens=1500):
    if not GROQ_API_KEY:
        return ""
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    try:
        response = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {GROQ_API_KEY}"},
            json={"model": "openai/gpt-oss-20b", "messages": messages, "temperature": 0.7, "max_tokens": max_tokens},
            timeout=60
        )
        if response.status_code == 200:
            return response.json()["choices"][0]["message"]["content"]
    except Exception:
        pass
    return ""

# -------------------------------------------------------------------
# دالة تحديث blog.html (مع استيراد مؤجل لـ BeautifulSoup)
# -------------------------------------------------------------------
def update_main_blog_page(article_info):
    """يضيف المقال الجديد إلى blog_index.json فقط.

    blog.html تعرض المقالات من الفهرس كبطاقات منسقة؛ لا تُحقن بطاقات
    غير منسقة في الصفحة (كانت تظهر قائمة مكررة فوق العنوان).
    """
    import json as _json
    import re as _re

    index_path = Path(__file__).parent.parent / "blog_index.json"
    try:
        data = _json.loads(index_path.read_text(encoding="utf-8")) if index_path.exists() else []
        if not isinstance(data, list):
            data = []
    except Exception as e:
        print(f"⚠️ خطأ قراءة blog_index.json: {e}")
        return

    url = article_info["url"]
    if any(isinstance(x, dict) and x.get("url") == url for x in data):
        print(f"ℹ️ المقال موجود أصلاً في الفهرس: {article_info['title']}")
        return

    summary = _re.sub(r"<[^>]+>", " ", str(article_info.get("summary", "")))
    summary = summary.replace("##", " ").replace("**", " ").replace("#", " ")
    summary = _re.sub(r"\s+", " ", summary).strip()
    summary = _re.sub(r"\s*/\s*Introduction\b", "", summary)
    summary = _re.sub(r"Introduction\s+to\s+[A-Za-z][A-Za-z' ]*?(?=[\u0600-\u06ff])", "", summary)
    summary = _re.sub(r"\bIntroduction\b\s*", "", summary)
    summary = _re.sub(r"^\s*[/\-–—]\s*", "", summary)
    summary = _re.sub(r"^مقدمة\s+العربية\s*:\s*", "", summary).strip()
    if len(summary) > 180:
        summary = summary[:180].rsplit(" ", 1)[0] + "…"

    data.insert(0, {
        "title": article_info["title"],
        "url": url,
        "date": article_info["date"],
        "category": article_info.get("category", "تفسير الأحلام"),
        "summary": summary,
        "lang": article_info.get("lang", "ar"),
    })
    index_path.write_text(_json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"✅ تم تحديث blog_index.json بإضافة: {article_info['title']}")


def _md_to_html(content):
    """Markdown بسيط -> HTML: ## عناوين، **عريض**، فقرات. بلا رموز خام."""
    import re as _re
    out = []
    for block in _re.split(r"\n\s*\n", str(content).strip()):
        # QA 2026-12-22: heading may share a block with its body (single
        # newline) — split lines so no raw "##" ever reaches the page.
        para = []
        def flush():
            if para:
                out.append("<p>" + "<br>".join(para) + "</p>")
                para.clear()
        for line in block.split("\n"):
            line = line.strip()
            if not line:
                continue
            line = _re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", line)
            if line.startswith("### "):
                flush(); out.append(f"<h3>{line[4:].strip()}</h3>")
            elif line.startswith("## "):
                flush(); out.append(f"<h2>{line[3:].strip()}</h2>")
            elif line.startswith("# "):
                flush(); out.append(f"<h2>{line[2:].strip()}</h2>")
            else:
                para.append(line)
        flush()
    html_out = "\n".join(out)
    html_out = _re.sub(r"<h2>\s*Introduction\s+to\s+[^<]+</h2>", "", html_out)
    html_out = _re.sub(r"(مقدمة)\s*/\s*Introduction", r"\1", html_out)
    return html_out

def save_blog_as_html(title, content, topic):
    blog_dir = Path(__file__).parent.parent / "blog"
    blog_dir.mkdir(exist_ok=True)
    slug = title.replace(" ", "-").replace("،", "").replace("؟", "")[:50]
    filename = f"{slug}-{date.today().strftime('%Y%m%d')}.html"
    import re as _re
    plain_content = _re.sub(r"<[^>]+>", " ", content).replace("##", " ").replace("**", " ").replace("#", " ")
    plain_content = _re.sub(r"\s+", " ", plain_content).strip()
    plain_content = _re.sub(r"\s*/\s*Introduction\b", "", plain_content)
    plain_content = _re.sub(r"Introduction\s+to\s+[A-Za-z][A-Za-z' ]*?(?=[\u0600-\u06ff])", "", plain_content)
    plain_content = _re.sub(r"\bIntroduction\b\s*", "", plain_content)
    plain_content = _re.sub(r"^\s*[/\-–—]\s*", "", plain_content)
    plain_content = _re.sub(r"^مقدمة\s+العربية\s*:\s*", "", plain_content).strip()
    summary = plain_content[:200].strip()
    
    # Get related posts for the article
    related = [
        {"title": "الإمام ابن سيرين: إمام المفسرين", "url": "/ibn-sirin-book.html"},
        {"title": "الأحلام في مصر القديمة", "url": "/ancient-egypt-dreams.html"},
        {"title": "معجم الرموز", "url": "/dream-symbols.html"},
    ]
    related_html = "\n".join([f'<li><a href="{r["url"]}">📖 {r["title"]}</a></li>' for r in related])
    
    # Get current date in Arabic
    arabic_months = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]
    current_date = date.today()
    arabic_date = f"{current_date.day} {arabic_months[current_date.month-1]} {current_date.year}"
    
    html = f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title} | Weaver نَسَّاج</title>
    <meta name="description" content="{summary[:150]}">
    <link rel="canonical" href="{SITE_URL}/blog/{_quote(filename)}">
    <meta property="article:published_time" content="{date.today().isoformat()}">
    <link rel="stylesheet" href="/css/article-template.css">
    <script src="/js/consent.js" data-ga-id="G-0KEHTRWRYB"></script>
    <style>@media(max-width:760px){{nav{{padding:1rem;flex-wrap:wrap;gap:.8rem;justify-content:center}}.nav-links{{gap:1rem;flex-wrap:wrap;justify-content:center}}.container{{padding:1rem}}.article-content{{padding:1.2rem}}.article-title{{font-size:1.9rem}}}}</style>
    <link href="https://fonts.googleapis.com/css2?family=Tajawal:wght@300;400;500;700;800;900&family=Cairo:wght@300;400;600;700;900&display=swap" rel="stylesheet">
    <style>
        :root {{
            --gold: #f0c060;
            --gold-light: #fde68a;
            --deep: #0a0514;
            --purple: #1e0a3c;
            --violet: #2d1060;
            --accent: #7c3aed;
            --accent2: #a855f7;
            --pink: #ec4899;
            --cyan: #06b6d4;
            --text: #e2d9f3;
        }}
        
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        
        body {{
            font-family: 'Tajawal', sans-serif;
            background: var(--deep);
            color: var(--text);
            line-height: 1.9;
        }}
        
        .bg-layer {{
            position: fixed; inset: 0; z-index: -1;
            background: radial-gradient(ellipse at 20% 50%, #1e0a3c 0%, transparent 60%),
                        radial-gradient(ellipse at 80% 20%, #0c0a3e 0%, transparent 50%),
                        #050210;
        }}
        
        nav {{
            padding: 1.2rem 3rem;
            display: flex; justify-content: space-between; align-items: center;
            background: rgba(5, 2, 16, 0.8);
            border-bottom: 1px solid rgba(124, 58, 237, 0.2);
        }}
        
        .logo a {{
            font-family: 'Cairo', sans-serif; font-size: 1.8rem; font-weight: 900;
            background: linear-gradient(135deg, var(--gold), var(--accent2));
            -webkit-background-clip: text; -webkit-text-fill-color: transparent;
            text-decoration: none;
        }}
        
        .nav-links {{
            display: flex; gap: 2rem; list-style: none;
        }}
        
        .nav-links a {{
            color: rgba(226, 217, 243, 0.7);
            text-decoration: none;
        }}
        
        .lang-toggle {{
            padding: 0.5rem 1rem;
            background: rgba(124, 58, 237, 0.2);
            border-radius: 20px;
            color: var(--gold);
            font-size: 0.9rem;
        }}
        
        .container {{
            max-width: 800px;
            margin: 0 auto;
            padding: 2rem;
        }}
        
        .article-header {{
            text-align: center;
            margin: 3rem 0;
        }}
        
        .article-title {{
            font-family: 'Cairo', sans-serif;
            font-size: 2.5rem;
            background: linear-gradient(135deg, var(--gold), var(--accent2));
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 1rem;
        }}
        
        .article-meta {{
            color: rgba(226, 217, 243, 0.5);
            font-size: 0.95rem;
        }}
        
        .article-content {{
            background: rgba(255, 255, 255, 0.02);
            border-radius: 20px;
            padding: 2.5rem;
            border: 1px solid rgba(124, 58, 237, 0.2);
        }}
        
        .article-content h2 {{
            color: var(--gold);
            font-family: 'Cairo', sans-serif;
            margin: 2.5rem 0 1rem;
            font-size: 1.5rem;
        }}
        
        .article-content p {{
            margin-bottom: 1.5rem;
            font-size: 1.1rem;
        }}
        
        .article-content ul {{
            margin: 1rem 0 1rem 2rem;
        }}
        
        .article-content li {{
            margin-bottom: 0.5rem;
        }}
        
        .related-posts {{
            margin-top: 3rem;
            padding: 2rem;
            background: rgba(124, 58, 237, 0.1);
            border-radius: 15px;
        }}
        
        .related-posts h3 {{
            color: var(--gold);
            margin-bottom: 1rem;
        }}
        
        .related-posts ul {{
            list-style: none;
        }}
        
        .related-posts li {{
            margin-bottom: 0.5rem;
        }}
        
        .related-posts a {{
            color: var(--text);
            text-decoration: none;
        }}
        
        .related-posts a:hover {{
            color: var(--gold);
        }}
        
        footer {{
            background: rgba(5, 2, 16, 0.8);
            border-top: 1px solid rgba(255, 255, 255, 0.06);
            padding: 3rem 2rem;
            text-align: center;
            margin-top: 3rem;
        }}
    </style>
</head>
<body>
    <div class="bg-layer"></div>
    
    <nav>
        <div class="logo"><a href="{SITE_URL}">Weaver نَسَّاج</a></div>
        <ul class="nav-links">
            <li><a href="{SITE_URL}">الرئيسية</a></li>
            <li><a href="{SITE_URL}/blog.html">المدونة</a></li>
            <li><a href="{SITE_URL}/#pricing">الأسعار</a></li>
            <li><a href="https://t.me/aidreamweaver_bot">البوت</a></li>
        </ul>
        <span class="lang-toggle">🇸🇦 🇬🇧</span>
    </nav>
    
    <div class="container">
        <article>
            <div class="article-header">
                <h1 class="article-title">{title}</h1>
                <div class="article-meta">📅 {arabic_date} • 🕒 8 دقائق قراءة • 🏛️ {topic.get('cat', 'الحضارات')}</div>
            </div>
            
            <div class="article-content">
                {_md_to_html(content)}
            </div>
            
            <div class="related-posts">
                <h3>مقالات ذات صلة</h3>
                <ul>
                    {related_html}
                </ul>
            </div>
        </article>
    </div>
    
    <footer>
        <div style="margin-bottom: 1rem;">
            <a href="{SITE_URL}" style="color: var(--gold); text-decoration: none; margin: 0 1rem;">الرئيسية</a>
            <a href="{SITE_URL}/blog.html" style="color: var(--gold); text-decoration: none; margin: 0 1rem;">المدونة</a>
            <a href="https://t.me/aidreamweaver_bot" style="color: var(--gold); text-decoration: none; margin: 0 1rem;">البوت</a>
        </div>
        <p>© 2026 Weaver نَسَّاج — موسوعة الأحلام والرموز</p>
    </footer>
<script src="/js/article-template.js" defer></script><script defer src="/js/customer-assistant.js"></script></body>
</html>"""
    with open(blog_dir / filename, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"✅ تم حفظ ملف HTML: {filename}")

    update_main_blog_page({
        "title": title,
        "date": date.today().strftime("%Y-%m-%d"),
        "summary": summary,
        "url": f"/blog/{filename}",
        "image": None
    })
    # Keep sitemap.xml current with the new article (the workflow may
    # not commit it; cf_build also regenerates it at deploy time).
    try:
        import importlib.util as _ilu
        _spec = _ilu.spec_from_file_location(
            "generate_sitemap",
            Path(__file__).parent.parent / "scripts" / "generate_sitemap.py")
        _mod = _ilu.module_from_spec(_spec)
        _spec.loader.exec_module(_mod)
        _mod.main()
    except Exception as _e:
        print(f"⚠️ sitemap regen failed: {_e}")

def generate_daily_blog():
    print(f"\n📝 توليد مقال يومي...")
    fresh = [t for t in BLOG_TOPICS if not _topic_already_published(t["title"])]
    if not fresh:
        print("⏭️ كل المواضيع منشورة سابقاً - تخطي النشر حتى تُضاف مواضيع جديدة")
        return None, ""
    topic = fresh[0]
    title = topic["title"]
    
    # Enhanced prompt for better bilingual content
    system = """أنت كاتب متخصص في تفسير الأحلام والتراث الإسلامي.
اكتب مقالاً شاملاً ومفصلاً (800-1200 كلمة) يتضمن:
1. مقدمة جذابة عن الموضوع
2. شرح تفصيلي للتاريخ والسياق
3. أمثلة من مصادر موثوقة (ابن سيرين، بردية تشيستر بيتي، الخ)
4. تفسيرات رمزية متعددة
5. خاتمة ونصائح للقراء
6. اكتب كل فقرة بالعربية ثم الإنجليزية (ازدواجية的语言)
استخدم لغة عربية فصيحة مع عناوين فرعية h2."""
    
    prompt = f"""اكتب مقالاً شاملاً بالتفصيل عن: {title}

المتطلبات:
- 800-1200 كلمة
- ازدواجية: كل فقرة بالعربية ثم الإنجليزية
- عناوين فرعية (h2) لتنظيم المحتوى
- أمثلة تاريخية موثوقة
- رموز الأحلام وتفسيراتها
- مصادر من التراث العربي والإسلامي والغربي"""
    
    content = generate_with_groq(prompt, system, max_tokens=3500)
    import re as _re2
    plain = _re2.sub(r"<[^>]+>", " ", content or "")
    if len(plain.split()) < 350 or (content or "").lower().count("<h2") + (content or "").count("## ") < 3:
        print("⏭️ محتوى غير كافٍ (<350 كلمة أو <3 عناوين) - تخطي النشر بدل مقال قالب")
        return None, ""

    if DB_AVAILABLE:
        try:
            init_db()
            slug = title.replace(" ", "-")[:60] + f"-{date.today().strftime('%Y%m%d')}"
            save_blog_post(title=title, content=content, slug=slug, category=topic["cat"], author="نَسَّاج AI", language="ar", tags=topic.get("tags", ""))
            print("✅ حفظ في قاعدة البيانات")
        except Exception as e:
            print(f"⚠️ خطأ قاعدة بيانات: {e}")

    save_blog_as_html(title, content, topic)
    return title, content

def post_to_telegram(content):
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHANNEL_ID:
        return False
    try:
        requests.post(
            f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage",
            json={"chat_id": TELEGRAM_CHANNEL_ID, "text": content, "parse_mode": "HTML"},
            timeout=30
        )
        print("✅ تم النشر على تيليجرام")
        return True
    except Exception:
        return False

def run_daily_marketing():
    print("\n📢 تشغيل التسويق...")
    topic = random.choice(MARKETING_TOPICS)
    post_content = f"🌙 {topic}\nفسّر أحلامك بالذكاء الاصطناعي!\n🔗 {SITE_URL}\n#تفسير_الأحلام #Weaver"
    post_to_telegram(post_content)
    if DB_AVAILABLE:
        try:
            log_marketing("telegram", post_content, "sent")
        except Exception:
            pass
    print("✅ تم التسويق")

def reset_daily_counters():
    print("\n🔄 إعادة تعيين العدادات...")
    if DB_AVAILABLE:
        try:
            reset_daily_dreams()
            print("✅ تم إعادة تعيين العدادات")
        except Exception as e:
            print(f"⚠️ خطأ: {e}")

def generate_daily_report():
    print("\n📊 توليد التقرير اليومي...")
    if DB_AVAILABLE:
        try:
            stats = get_platform_stats()
            report = f"📊 تقرير Weaver - {date.today()}"
            post_to_telegram(report)
        except Exception as e:
            print(f"⚠️ خطأ في التقرير: {e}")

def setup_schedule():
    schedule.every().day.at("08:00").do(generate_daily_blog)
    schedule.every().day.at("10:00").do(run_daily_marketing)
    schedule.every().day.at("15:00").do(run_daily_marketing)
    schedule.every().day.at("20:00").do(run_daily_marketing)
    schedule.every().day.at("00:00").do(reset_daily_counters)
    schedule.every().day.at("21:00").do(generate_daily_report)

def run_once():
    print("🚀 تشغيل مرة واحدة...")
    generate_daily_blog()
    run_daily_marketing()
    generate_daily_report()
    print("✅ اكتملت المهام")

def run_continuous():
    print("🚀 تشغيل مستمر...")
    setup_schedule()
    generate_daily_blog()
    run_daily_marketing()
    while True:
        schedule.run_pending()
        time.sleep(60)

if __name__ == "__main__":
    if "--once" in sys.argv:
        run_once()
    else:
        run_continuous()
