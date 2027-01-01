#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوت نشر المقالات اليومي لمنصة نَسَّاج الأحلام
يقوم بتوليد مقالات تلقائية عن تفسير الأحلام بالذكاء الاصطناعي
"""

import os
import sys
from datetime import datetime, timezone
import json
import random
import logging
import hashlib
import re
import unicodedata
from pathlib import Path
from urllib.parse import quote

# إعداد الـ logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('bot.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# محاولة استيراد المكتبات المطلوبة
try:
    from groq import Groq
    logger.info("✅ تم استيراد مكتبة Groq بنجاح")
except ImportError as e:
    logger.error(f"❌ فشل استيراد Groq: {e}")
    logger.info("محاولة التثبيت...")
    os.system("pip install groq")
    from groq import Groq

try:
    import requests
    logger.info("✅ تم استيراد مكتبة requests بنجاح")
except ImportError:
    logger.error("❌ فشل استيراد requests")
    os.system("pip install requests")
    import requests


class DailyBlogBot:
    """بوت توليد المقالات اليومية"""
    
    def __init__(self):
        """تهيئة البوت"""
        self.groq_api_key = os.getenv('GROQ_API_KEY')
        self.openai_api_key = os.getenv('OPENAI_API_KEY')
        
        if not self.groq_api_key:
            logger.warning("⚠️ GROQ_API_KEY غير موجود - سيتم استخدام محتوى احتياطي")
        
        self.client = None
        if self.groq_api_key:
            try:
                self.client = Groq(api_key=self.groq_api_key)
                logger.info("✅ تم تهيئة Groq client بنجاح")
            except Exception as e:
                logger.error(f"❌ فشل تهيئة Groq client: {e}")
        
        # مواضيع المقالات
        self.topics = [
            "تفسير حلم الماء في المنام",
            "رؤية الثعبان في الحلم - التفسير الشامل",
            "تفسير حلم الطيران في السماء",
            "رؤية الموت في المنام - المعاني والدلالات",
            "تفسير حلم النار والحريق",
            "رؤية الحيوانات في الأحلام",
            "تفسير حلم السقوط من مكان عالٍ",
            "رؤية الأشخاص الموتى في المنام",
            "تفسير حلم المال والثروة",
            "رؤية البحر في المنام",
            "تفسير حلم الزواج للعزباء",
            "رؤية الحمل في المنام",
            "تفسير حلم السفر والرحلات",
            "رؤية المطر في الحلم",
            "تفسير حلم البكاء والحزن"
        ]
        
        # قوالب HTML للمقالات
        self.html_template = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <script src="/js/consent.js" data-ga-id="G-0KEHTRWRYB"></script>
    <title>{title} | نَسَّاج الأحلام</title>
    <meta name="description" content="{description}">
    <meta name="keywords" content="تفسير الأحلام, {keywords}">
    
    <!-- Open Graph -->
    <meta property="og:title" content="{title}">
    <meta property="og:description" content="{description}">
    <meta property="og:type" content="article">
    <meta property="og:url" content="https://aidreamweaver.store/blog/{slug_url}.html">
    <meta property="og:image" content="https://aidreamweaver.store/og-image.jpg">
    <meta property="article:published_time" content="{published_iso}">
    <meta name="author" content="Weaver NEO MindWeave">
    <link rel="canonical" href="https://aidreamweaver.store/blog/{slug_url}.html">
    <link rel="stylesheet" href="/css/main.css">
    <link rel="stylesheet" href="/css/article-template.css">
</head>
<body>
    <header>
        <nav>
            <div class="container">
                <a href="/" class="logo">🌙 نَسَّاج الأحلام</a>
                <ul class="nav-links">
                    <li><a href="/">الرئيسية</a></li>
                    <li><a href="/blog.html">المدونة</a></li>
                    <li><a href="/app/analyze.html">تفسير حلمك</a></li>
                    <li><a href="/about.html">من نحن</a></li>
                </ul>
            </div>
        </nav>
    </header>

    <main class="article-page">
        <article class="container">
            <header class="article-header">
                <h1>{title}</h1>
                <img class="wv-hero" src="/og-image.jpg" alt="" loading="lazy" onerror="this.onerror=null;this.src='/og-image.jpg'">
                <div class="article-meta">
                    <span class="date">📅 <time datetime="{published_iso}">{date} {time} UTC</time></span>
                    <span class="author">✍️ Weaver NEO MindWeave</span>
                    <span class="reading-time">⏱️ {reading_time} دقائق قراءة</span>
                </div>
            </header>

            <div class="article-content">
                {content}
            </div>

            <footer class="article-footer">
                <div class="tags">
                    {tags}
                </div>
                
                <div class="wv-related"><h3>مقالات ذات صلة</h3><ul><li><a href="/blog.html">المدونة</a></li></ul></div>
                <div class="wv-cta"><a href="/app/analyze.html">فسّر حلمك الآن على Weaver</a></div>
                <div class="share-buttons">
                    <h3>شارك المقال:</h3>
                    <button onclick="shareOnTwitter()">🐦 تويتر</button>
                    <button onclick="shareOnFacebook()">📘 فيسبوك</button>
                    <button onclick="shareOnWhatsApp()">💬 واتساب</button>
                </div>
            </footer>
        </article>
    </main>

    <footer class="site-footer">
        <div class="container">
            <p>© 2026 نَسَّاج الأحلام - منصة تفسير الأحلام بالذكاء الاصطناعي</p>
        </div>
    </footer>

    <script src="/js/article-template.js" defer></script>
</body>
</html>"""
    
    def generate_article_with_ai(self, topic):
        """توليد مقال باستخدام AI"""
        providers = [
            ("Groq", os.environ.get("GROQ_API_KEY", ""), "https://api.groq.com/openai/v1/chat/completions", os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b")),
            ("NVIDIA", os.environ.get("NVIDIA_API_KEY", ""), "https://integrate.api.nvidia.com/v1/chat/completions", os.environ.get("NVIDIA_MODEL", "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning")),
            ("OpenRouter", os.environ.get("OPENROUTER_API_KEY", "") or os.environ.get("OPENROUTER_KEY", ""), "https://openrouter.ai/api/v1/chat/completions", os.environ.get("OPENROUTER_MODEL", "openai/gpt-oss-120b:free")),
            ("OpenAI", self.openai_api_key, "https://api.openai.com/v1/chat/completions", os.environ.get("OPENAI_MODEL", "gpt-4o-mini")),
        ]
        providers = [x for x in providers if x[1]]
        if not providers:
            logger.warning("⚠️ لا مفتاح AI متاح - تخطي النشر (لا ننشر قالباً احتياطياً مكرراً)")
            return None
        
        try:
            logger.info(f"🤖 توليد مقال عن: {topic}")
            
            prompt = f"""أنت كاتب محترف متخصص في تفسير الأحلام. اكتب مقالاً شاملاً عن "{topic}" بالعربية.

يجب أن يتضمن المقال:
1. مقدمة جذابة (100-150 كلمة)
2. المعنى الرئيسي للحلم (200-300 كلمة)
3. التفسيرات المختلفة حسب السياق (300-400 كلمة)
4. الرموز والدلالات (200-250 كلمة)
5. خاتمة ملهمة (100-150 كلمة)

استخدم تنسيق HTML مع عناوين <h2> و <h3> وفقرات <p>.
اجعل المحتوى غنياً بالمعلومات ومفيداً للقارئ."""

            content = None
            for name, key, url, model in providers:
                try:
                    r = requests.post(url, headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                        json={"model": model, "messages": [
                            {"role": "system", "content": "أنت خبير في تفسير الأحلام وكتابة المحتوى العربي."},
                            {"role": "user", "content": prompt}], "temperature": 0.8, "max_tokens": 2000}, timeout=90)
                    if r.status_code == 200:
                        content = r.json()["choices"][0]["message"]["content"]
                        logger.info(f"✅ مزود AI: {name} / {model}")
                        break
                    logger.warning(f"⚠️ {name} HTTP {r.status_code}")
                except Exception as exc:
                    logger.warning(f"⚠️ {name} failed: {exc}")
            if not content:
                return None
            logger.info(f"✅ تم توليد المقال بنجاح ({len(content)} حرف)")
            return content
            
        except Exception as e:
            logger.error(f"❌ فشل توليد المقال: {e} - تخطي النشر بدل قالب مكرر")
            return None
    
    def generate_fallback_article(self, topic):
        """توليد مقال احتياطي عند فشل AI"""
        logger.info("📝 إنشاء مقال احتياطي...")
        
        return f"""
<h2>مقدمة</h2>
<p>يعتبر {topic} من الأحلام الشائعة التي يراها الكثيرون، وله دلالات ومعانٍ عميقة في عالم تفسير الأحلام.</p>

<h2>التفسير العام</h2>
<p>يشير {topic} في المنام إلى العديد من المعاني والدلالات التي تختلف باختلاف سياق الحلم وحالة الرائي.</p>

<h3>للعزباء</h3>
<p>قد يرمز هذا الحلم للعزباء إلى تغييرات إيجابية قادمة في حياتها.</p>

<h3>للمتزوجة</h3>
<p>بالنسبة للمرأة المتزوجة، قد يدل الحلم على استقرار الحياة الأسرية.</p>

<h3>للرجل</h3>
<p>أما بالنسبة للرجل، فقد يشير الحلم إلى النجاح في العمل أو المشاريع.</p>

<h2>الدلالات الإيجابية</h2>
<p>من بين الدلالات الإيجابية لهذا الحلم:</p>
<ul>
    <li>تحقيق الأهداف والطموحات</li>
    <li>تحسن الأحوال المادية</li>
    <li>السعادة والراحة النفسية</li>
</ul>

<h2>الدلالات السلبية</h2>
<p>في بعض الحالات، قد يحمل الحلم دلالات تحذيرية مثل:</p>
<ul>
    <li>وجود عقبات في الطريق</li>
    <li>الحاجة إلى الحذر في اتخاذ القرارات</li>
    <li>التنبيه لأمور تحتاج إلى اهتمام</li>
</ul>

<h2>نصائح عملية</h2>
<p>إذا رأيت هذا الحلم، يُنصح بما يلي:</p>
<ul>
    <li>التفكر في حالتك النفسية الحالية</li>
    <li>تدوين تفاصيل الحلم فور الاستيقاظ</li>
    <li>الاستعانة بالله والدعاء</li>
</ul>

<h2>خاتمة</h2>
<p>تذكر أن تفسير الأحلام علم واسع، والتفسيرات تختلف باختلاف السياق والظروف. نسأل الله أن يرينا وإياكم في المنام ما يسرنا.</p>
"""
    

    # ---- anti-duplicate / anti-placeholder guards (2026-12-18) ----
    MIN_WORDS = 350
    PLACEHOLDER_MARKERS = ("lorem ipsum", "placeholder", "todo", "قيد الإنشاء",
                           "محتوى احتياطي", "يعتبر {topic}")

    @staticmethod
    def _normalize(text):
        text = unicodedata.normalize("NFKC", str(text)).lower()
        text = re.sub(r"[\u064b-\u0652\u0640]", "", text)  # Arabic diacritics/tatweel
        return re.sub(r"[^\w\u0600-\u06ff]+", " ", text).strip()

    def _published_corpus(self):
        """Normalized titles/filenames/index text of everything already published."""
        root = Path(__file__).resolve().parent
        parts = []
        for d in (root / "templates", root / "blog", root / "articles"):
            if d.is_dir():
                parts += [f.stem for f in d.glob("*.html")]
        for name in ("templates/blog.html", "blog.html", "blog_index.json"):
            f = root / name
            if f.is_file():
                try:
                    parts.append(f.read_text(encoding="utf-8", errors="ignore"))
                except OSError:
                    pass
        return self._normalize(" \n ".join(parts))

    def _topic_already_published(self, topic, corpus):
        return self._normalize(topic) in corpus

    def _is_real_content(self, content):
        if not content:
            return False
        plain = re.sub(r"<[^>]+>", " ", content)
        words = plain.split()
        if len(words) < self.MIN_WORDS:
            logger.warning(f"⚠️ محتوى قصير ({len(words)} كلمة < {self.MIN_WORDS}) - تخطي النشر")
            return False
        if content.lower().count("<h2") < 3:
            logger.warning("⚠️ محتوى بلا بنية مقال حقيقية (<3 عناوين h2) - تخطي النشر")
            return False
        low = plain.lower()
        if any(m in low for m in self.PLACEHOLDER_MARKERS):
            logger.warning("⚠️ محتوى يحمل علامات قالب/placeholder - تخطي النشر")
            return False
        # identical body already on disk under another date/title?
        digest = hashlib.sha256(self._normalize(plain).encode("utf-8")).hexdigest()
        root = Path(__file__).resolve().parent
        for d in (root / "templates", root / "blog"):
            if not d.is_dir():
                continue
            for f in d.glob("*.html"):
                try:
                    old = f.read_text(encoding="utf-8", errors="ignore")
                except OSError:
                    continue
                old_plain = re.sub(r"<[^>]+>", " ", old)
                if digest == hashlib.sha256(self._normalize(old_plain).encode("utf-8")).hexdigest():
                    logger.warning(f"⚠️ نفس نص المقال منشور سابقاً في {f.name} - تخطي النشر")
                    return False
        return True


    @staticmethod
    def _strip_introduction(text):
        """Remove English 'Introduction' scaffolding from Arabic articles."""
        s = str(text or "")
        s = re.sub(r"<h2>\s*Introduction\s+to\s+[^<]+</h2>", "", s)
        s = re.sub(r"(مقدمة)\s*/\s*Introduction", r"\1", s)
        s = re.sub(r"Introduction\s+to\s+[A-Za-z][A-Za-z' ]*?(?=[\u0600-\u06ff])", "", s)
        s = re.sub(r"\s*/\s*Introduction\b", "", s)
        s = re.sub(r"\bIntroduction\b\s*", "", s)
        return s

    def create_blog_post(self):
        """إنشاء مقال مدونة جديد"""
        try:
            # اختيار أول موضوع لم يُنشر من قبل (لا عشوائي: العشوائي من 15 موضوعاً
            # كان يعيد نشر نفس العناوين كل يوم ويصنع بطاقات مكررة)
            corpus = self._published_corpus()
            fresh = [t for t in self.topics if not self._topic_already_published(t, corpus)]
            if not fresh:
                logger.info("⏭️ كل المواضيع منشورة سابقاً - تخطي النشر اليوم (أضف مواضيع جديدة لاستئناف النشر)")
                return True
            topic = fresh[0]
            logger.info(f"📌 الموضوع المختار: {topic}")

            # توليد المحتوى - بلا محتوى حقيقي لا ننشر شيئاً
            content = self._strip_introduction(self.generate_article_with_ai(topic))
            if not self._is_real_content(content):
                logger.info("⏭️ لا محتوى حقيقي كافٍ - تخطي النشر اليوم بدل مقال قالب مكرر")
                return True
            
            # إنشاء البيانات الوصفية
            date = datetime.now(timezone.utc)
            slug = f"{date.strftime('%Y-%m-%d')}-{topic.replace(' ', '-')}"
            
            # حساب وقت القراءة (متوسط 200 كلمة/دقيقة)
            word_count = len(content.split())
            reading_time = max(1, word_count // 200)
            
            # التوصيف
            description = f"تفسير شامل ومفصل عن {topic} في المنام مع الدلالات والمعاني المختلفة."
            keywords = f"{topic}, تفسير الأحلام, رؤيا, منام"
            
            # الوسوم
            tags_list = topic.split()[:3]
            tags_html = " ".join([f'<span class="tag">#{tag}</span>' for tag in tags_list])
            
            # ملء القالب
            html_content = self.html_template.format(
                title=topic,
                description=description,
                keywords=keywords,
                slug=slug,
                slug_url=quote(slug),
                date=date.strftime('%Y-%m-%d'),
                time=date.strftime('%H:%M'),
                published_iso=date.isoformat(),
                reading_time=reading_time,
                content=content,
                tags=tags_html
            )
            
            # حفظ الملف
            filename = f"{slug}.html"
            templates_dir = Path(__file__).resolve().parent / 'blog'
            if (templates_dir / filename).exists():
                logger.info(f"⏭️ {filename} موجود سابقاً - تخطي النشر")
                return True
            templates_dir.mkdir(parents=True, exist_ok=True)
            with open(templates_dir / filename, 'w', encoding='utf-8') as f:
                f.write(html_content)
            
            logger.info(f"✅ تم إنشاء المقال: {filename}")
            
            # تحديث صفحة المدونة
            self.update_blog_index(topic, slug, description, date)
            
            return True
            
        except Exception as e:
            logger.error(f"❌ فشل إنشاء المقال: {e}")
            return False
    
    def update_blog_index(self, title, slug, description, date):
        """Add the article to root blog_index.json (what blog.html renders)
        and regenerate sitemap.xml. The old version edited
        templates/blog.html, which is never published, so new articles
        were orphaned: unlisted and out of the sitemap."""
        try:
            root = Path(__file__).resolve().parent
            index_file = root / 'blog_index.json'
            data = json.loads(index_file.read_text(encoding='utf-8')) \
                if index_file.exists() else []
            if not isinstance(data, list):
                data = []
            url = f"/blog/{slug}.html"
            if any(isinstance(x, dict) and x.get("url") == url for x in data):
                logger.info("⏭️ المقال موجود في الفهرس - لا تكرار")
                return
            data.insert(0, {
                "title": title, "url": url,
                "date": date.strftime("%Y-%m-%d"),
                "category": "تفسير الأحلام",
                "summary": description, "lang": "ar",
            })
            index_file.write_text(
                json.dumps(data, ensure_ascii=False, indent=1),
                encoding='utf-8')
            logger.info("✅ تم تحديث blog_index.json")
            try:
                import importlib.util as _ilu
                _spec = _ilu.spec_from_file_location(
                    "generate_sitemap", root / "scripts" / "generate_sitemap.py")
                _mod = _ilu.module_from_spec(_spec)
                _spec.loader.exec_module(_mod)
                _mod.main()
            except Exception as _e:
                logger.warning(f"⚠️ sitemap regen failed: {_e}")
        except Exception as e:
            logger.error(f"❌ فشل تحديث فهرس المدونة: {e}")


def main():
    """الوظيفة الرئيسية"""
    try:
        logger.info("🚀 بدء تشغيل البوت...")
        
        bot = DailyBlogBot()
        success = bot.create_blog_post()
        
        if success:
            logger.info("✅ تم تنفيذ البوت بنجاح!")
            return 0
        else:
            logger.error("❌ فشل تنفيذ البوت")
            return 1
            
    except Exception as e:
        logger.error(f"❌ خطأ فادح: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
