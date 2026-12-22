/* Weaver unified article template v1: date/time (truthful), author, hero, TOC, share, related, CTA. AR/EN, responsive. */
(function(){
"use strict";
/* QA 2026-12-22: every article gets analytics-consent + assistant, and any
   leftover raw-Markdown heading paragraph renders as a real heading. */
(function(){try{
 if(!document.querySelector('script[src*="/js/consent.js"]')){var c=document.createElement('script');c.src='/js/consent.js';c.setAttribute('data-ga-id','G-0KEHTRWRYB');document.head.appendChild(c);}
 if(!document.querySelector('script[src*="customer-assistant"]')&&!window.__weaverAssistantLoaded){var a=document.createElement('script');a.src='/js/customer-assistant.js';a.defer=true;document.head.appendChild(a);}
 document.querySelectorAll('p').forEach(function(p){if(p.closest('.code-block,pre,code'))return;var m=p.textContent.trim().match(/^(#{1,3})\s+(.+)$/);if(m&&p.children.length===0){var h=document.createElement(m[1].length===1?'h2':'h'+(m[1].length+1));h.textContent=m[2].trim();p.replaceWith(h);}});
}catch(e){}})();
if(document.querySelector('.wv-article'))return;
var path=location.pathname;
if(!/(\/articles\/|\/blog\/|\/templates\/|\/reports\/|dream|ibn-sirin|freud|chester|babylonian|greek|islamic|ancient|lucid|rem-sleep|tatir|artimidoros)/i.test(path))return;
var text=(document.body?document.body.innerText:'')||'';
var ar=(text.match(/[\u0600-\u06FF]/g)||[]).length, en=(text.match(/[A-Za-z]/g)||[]).length;
var lang=document.documentElement.lang||'';
if(ar>en*0.5){lang='ar';document.documentElement.lang='ar';document.documentElement.dir='rtl';}
else if(en>ar){lang='en';document.documentElement.lang='en';document.documentElement.dir='ltr';}
var isAr=lang.indexOf('ar')===0;
var T=isAr?{author:'الكاتب / المصدر: Weaver NEO MindWeave',pub:'تاريخ النشر',timeNote:'(الوقت غير مسجّل في بيانات المقال)',noDate:'تاريخ النشر غير مسجّل في بيانات المقال',toc:'فهرس المحتويات',share:'شارك المقال',copy:'نسخ الرابط',copied:'تم النسخ ✓',related:'مقالات ذات صلة',cta:'فسّر حلمك الآن على Weaver',more:'تصفّح المدونة'}:{author:'Author / Source: Weaver NEO MindWeave',pub:'Published',timeNote:'(time not recorded in article metadata)',noDate:'Publication date not recorded in article metadata',toc:'Table of contents',share:'Share this article',copy:'Copy link',copied:'Copied ✓',related:'Related articles',cta:'Interpret your dream now on Weaver',more:'Browse the blog'};
// truthful date/time: meta / JSON-LD / <time> first, then filename date
var dt='',hasTime=false;
var m=document.querySelector('meta[property="article:published_time"]')||document.querySelector('meta[name="date"]');
if(m&&m.content)dt=m.content.trim();
if(!dt){var ld=document.querySelectorAll('script[type="application/ld+json"]');for(var i=0;i<ld.length;i++){var mm=ld[i].textContent.match(/"datePublished"\s*:\s*"([^"]+)"/);if(mm){dt=mm[1];break;}}}
if(!dt){var tm=document.querySelector('time[datetime]');if(tm)dt=tm.getAttribute('datetime');}
if(!dt){var f=decodeURIComponent(path).match(/(20\d{2})-?(\d{2})-?(\d{2})/);if(f)dt=f[1]+'-'+f[2]+'-'+f[3];}
if(dt&&/T\d{2}:\d{2}/.test(dt))hasTime=true;
var dateLabel=T.noDate;
if(dt){var d=new Date(dt);if(!isNaN(d)){dateLabel=T.pub+': '+(hasTime?d.toLocaleString(isAr?'ar':'en-GB',{dateStyle:'medium',timeStyle:'short'}):dt.slice(0,10)+' '+T.timeNote);}else dateLabel=T.pub+': '+dt;}
// head meta: canonical/author/og (only if missing; duplicates keep their existing canonical/noindex)
function meta(sel,attrs){if(!document.querySelector(sel)){var e=document.createElement('meta');for(var k in attrs)e.setAttribute(k,attrs[k]);document.head.appendChild(e);}}
if(!document.querySelector('link[rel="canonical"]')){var c=document.createElement('link');c.rel='canonical';c.href=location.origin+path;document.head.appendChild(c);}
meta('meta[name="author"]',{name:'author',content:'Weaver NEO MindWeave'});
var title=(document.title||'').replace(/\s*\|\s*Weaver.*$/,'');
var desc=(document.querySelector('meta[name="description"]')||{}).content||'';
meta('meta[property="og:title"]',{property:'og:title',content:title});
meta('meta[property="og:description"]',{property:'og:description',content:desc});
meta('meta[property="og:type"]',{property:'og:type',content:'article'});
meta('meta[property="og:url"]',{property:'og:url',content:location.href.split('#')[0]});
if(dt)meta('meta[property="article:published_time"]',{property:'article:published_time',content:dt});
if(!document.querySelector('link[href$="article-template.css"]')){var l=document.createElement('link');l.rel='stylesheet';l.href='/css/article-template.css';document.head.appendChild(l);}
// hero: og:image -> first article img -> fallback
var og=(document.querySelector('meta[property="og:image"]')||{}).content;
var firstImg=document.querySelector('article img, main img');
var heroSrc=og||(firstImg?firstImg.src:'/og-image.jpg');
var wrap=document.createElement('section');wrap.className='wv-article';wrap.setAttribute('aria-label',isAr?'بيانات المقال':'Article information');
wrap.innerHTML='<img class="wv-hero" alt="" loading="lazy"><div class="wv-meta"><span class="wv-author"></span><span class="wv-date"></span></div>';
wrap.querySelector('.wv-hero').src=heroSrc;
wrap.querySelector('.wv-hero').onerror=function(){this.onerror=null;this.src='/og-image.jpg';};
wrap.querySelector('.wv-author').textContent=T.author;
var timeEl=document.createElement('time');if(dt)timeEl.dateTime=dt;timeEl.textContent=dateLabel;
wrap.querySelector('.wv-date').appendChild(timeEl);
var h1=document.querySelector('h1');
if(h1&&h1.parentNode)h1.parentNode.insertBefore(wrap,h1.nextSibling);else if(document.body)document.body.insertBefore(wrap,document.body.firstChild);
// TOC from h2/h3
var heads=[].slice.call(document.querySelectorAll('h2,h3')).filter(function(h){return h.textContent.trim()&&!h.closest('.wv-article,.wv-share,.wv-related,.wv-cta');});
if(heads.length>=2){var toc=document.createElement('nav');toc.className='wv-toc';toc.innerHTML='<h2></h2><ol></ol>';toc.querySelector('h2').textContent=T.toc;
heads.forEach(function(h,i){if(!h.id)h.id='wv-section-'+(i+1);var li=document.createElement('li');var a=document.createElement('a');a.href='#'+h.id;a.textContent=h.textContent.trim();li.appendChild(a);toc.querySelector('ol').appendChild(li);});
wrap.appendChild(toc);}
// share + related + CTA at end of article/main/body
var url=encodeURIComponent(location.href.split('#')[0]),ttl=encodeURIComponent(title);
var foot=document.createElement('div');
foot.innerHTML='<section class="wv-share"><h2></h2><div class="wv-btns">'
+'<a target="_blank" rel="noopener" href="https://twitter.com/intent/tweet?url='+url+'&text='+ttl+'">X</a>'
+'<a target="_blank" rel="noopener" href="https://www.facebook.com/sharer/sharer.php?u='+url+'">Facebook</a>'
+'<a target="_blank" rel="noopener" href="https://wa.me/?text='+ttl+'%20'+url+'">WhatsApp</a>'
+'<a target="_blank" rel="noopener" href="https://t.me/share/url?url='+url+'&text='+ttl+'">Telegram</a>'
+'<button type="button" class="wv-copy"></button></div></section>'
+'<section class="wv-related"><h2></h2><ul></ul></section>'
+'<section class="wv-cta"><a href="/app/analyze.html"></a><a href="/blog.html"></a></section>';
foot.querySelector('.wv-share h2').textContent=T.share;
foot.querySelector('.wv-copy').textContent=T.copy;
foot.querySelector('.wv-copy').onclick=function(){var b=this;if(navigator.clipboard)navigator.clipboard.writeText(location.href).then(function(){b.textContent=T.copied;});};
foot.querySelector('.wv-related h2').textContent=T.related;
var cta=foot.querySelectorAll('.wv-cta a');cta[0].textContent=T.cta;cta[1].textContent=T.more;
var host=document.querySelector('article')||document.querySelector('main')||document.body;host.appendChild(foot);
function renderRelated(items){var ul=foot.querySelector('.wv-related ul');ul.innerHTML='';
 items.slice(0,5).forEach(function(it){var li=document.createElement('li');var a=document.createElement('a');a.href=it.url;a.textContent=it.title;li.appendChild(a);ul.appendChild(li);});
 if(!items.length)foot.querySelector('.wv-related').style.display='none';}
fetch('/blog_index.json').then(function(r){return r.json();}).then(function(items){
 var mine=items.filter(function(it){return it.url!==path;});
 var same=mine.filter(function(it){var t=(it.title.match(/[\u0600-\u06FF]/g)||[]).length;return isAr?t>3:t<=3;});
 renderRelated((same.length?same:mine));
}).catch(function(){renderRelated([{title:isAr?'تفسير حلم السقوط':'Falling Dream Meaning',url:isAr?'/blog/20261216-falling-dream-meaning-ar.html':'/blog/20261216-falling-dream-meaning-en.html'},{title:isAr?'المدونة':'Blog',url:'/blog.html'}]);});
// JSON-LD
var ld2=document.createElement('script');ld2.type='application/ld+json';
ld2.textContent=JSON.stringify({'@context':'https://schema.org','@type':'Article',headline:title,description:desc,inLanguage:lang,author:{'@type':'Organization',name:'Weaver NEO MindWeave'},publisher:{'@type':'Organization',name:'Weaver NEO MindWeave'},mainEntityOfPage:location.href.split('#')[0],image:heroSrc,datePublished:dt||undefined});
document.head.appendChild(ld2);
})();
