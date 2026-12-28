/* Weaver customer assistant: asks the shared AI assistant endpoint
   (MindWeave server, site=weaver) and always answers with a local
   fallback if the network or AI provider is unavailable. */
(() => {
  'use strict';
  if (window.__weaverAssistantLoaded) return;
  window.__weaverAssistantLoaded = true;

  let ar = (document.documentElement.lang || 'ar').startsWith('ar');
  const TEXTS = { ar: { title: 'مساعد Weaver', subtitle: 'اسأل عن حلمك أو العروض والأسعار — أو أي سؤال.', placeholder: 'اكتب سؤالك أو حلمك…', send: 'إرسال', greeting: 'مرحباً بك في Weaver 🌙 اسألني عن حلمك، أو عن العروض: تفسير مختصر مجاني، تقرير كامل PDF بـ4.99 €، أو باقة 5 تقارير بـ14.99 €.', loading: 'جارٍ التفكير…', open: 'مساعد Weaver', close: 'إغلاق',
        chips: ['شنو العروض والأسعار؟', 'حلمت أني أطير، شنو معناه؟', 'كيفاش نطلب التقرير الكامل؟'] }, en: { title: 'Weaver Assistant', subtitle: 'Ask about your dream, offers and prices — or anything.', placeholder: 'Write your question or dream…', send: 'Send', greeting: 'Welcome to Weaver 🌙 Ask about your dream, or our offers: free short interpretation, full PDF report 4.99 EUR, or 5 reports for 14.99 EUR.', loading: 'Thinking…', open: 'Weaver Assistant', close: 'Close',
        chips: ['What are the offers and prices?', 'I dreamed I was flying, what does it mean?', 'How do I order the full report?'] } };
  let text = ar ? TEXTS.ar : TEXTS.en;

  function localAnswer(q) {
    const s = String(q || '').toLowerCase();
    if (/عرض|عروض|سعر|أسعار|شراء|دفع|paypal|واتساب|offer|price|buy|pay|order|طلب/.test(s)) {
      return ar
        ? 'عروض Weaver واضحة: التفسير المختصر مجاني (/app/analyze.html). التقرير الكامل PDF لحلم واحد بـ4.99 €، وباقة 5 تقارير خلال الشهر بـ14.99 €. الطلب يدوياً عبر واتساب من قسم العروض بالصفحة الرئيسية (أزرار PayPal متوقفة حالياً، ولا اشتراكات)، ويُتفق على الدفع ووقت التسليم قبل الدفع — لا وعد بتسليم فوري. كتبنا عبر Gumroad بشروطه. عروض الشركاء في /app/offers.html خارجية وقد تدفع عمولة للموقع، راجع شروطها أولاً.'
        : 'Weaver offers: short interpretation is free (/app/analyze.html). A full PDF report is 4.99 EUR for one dream or 14.99 EUR for 5 reports in a month, ordered manually via WhatsApp from the homepage offers section (PayPal buttons are paused; no subscriptions). Payment and delivery time are agreed before you pay — no instant-delivery promise. Our books are sold by Gumroad under its terms. Partner offers at /app/offers.html are third-party and may pay the site a commission; check their terms first.';
    }
    if (/اشتراك|استرداد|refund|subscription|cancel|إلغاء/.test(s)) {
      return ar
        ? 'لا توجد اشتراكات حالياً ولا تجديد تلقائي، ولا نعد بضمان استرداد عام أو تسليم فوري. التقرير يُطلب يدوياً عبر واتساب ويُتفق على الدفع والتسليم قبل الدفع؛ إن لم يصلك تقرير متفق عليه راسلنا عبر واتساب لحلّه. كتب Gumroad تخضع لسياسة استرداد Gumroad.'
        : 'There are currently no subscriptions or auto-renewal, and we promise no blanket refund guarantee or instant delivery. Reports are ordered manually via WhatsApp with payment and delivery agreed first; if an agreed report does not arrive, message us on WhatsApp to resolve it. Gumroad books follow Gumroad refund policy.';
    }
    if (/حلم|رؤيا|منام|تفسير|dream|أطير|طيران|flying/.test(s)) {
      return ar
        ? 'اكتب حلمك بتفاصيله (من كان فيه؟ ما شعورك؟ كيف انتهى؟) وسأساعدك على قراءة رموزه بهدوء. التفسير المختصر مجاني في /app/analyze.html، ولتقرير كامل PDF اطلبه من قسم العروض. تذكير: التفسير للتأمل والترفيه، ليس تنبؤاً ولا نصيحة طبية أو مالية.'
        : 'Tell me your dream in detail (who was in it, how you felt, how it ended) and I will help read its symbols calmly. Short interpretation is free at /app/analyze.html; a full PDF report is in the offers section. Interpretation is for reflection and entertainment, not prediction or medical/financial advice.';
    }
    if (/سلام|مرحب|hello|hi\b/.test(s)) return text.greeting;
    return ar
      ? 'أقدر أساعدك في Weaver: تفسير مختصر مجاني (/app/analyze.html)، تقرير كامل PDF بـ4.99 € أو باقة 5 بـ14.99 € من قسم العروض، ومدونة الأحلام (/blog.html). اكتب حلمك أو سؤالك وسأجيبك.'
      : 'I can help on Weaver: free short interpretation (/app/analyze.html), a full PDF report for 4.99 EUR or 5 for 14.99 EUR in the offers section, and the dream blog (/blog.html). Write your dream or question and I will answer.';
  }

  const style = document.createElement('style');
  style.textContent = `
    .wv-ai-toggle{position:fixed;z-index:9998;bottom:22px;inset-inline-end:22px;width:58px;height:58px;border:0;border-radius:50%;background:linear-gradient(135deg,#ec4899,#7c3aed);color:#fff;box-shadow:0 14px 34px rgba(124,58,237,.35);font-size:24px;cursor:pointer}
    .wv-ai-panel{position:fixed;z-index:9999;bottom:92px;inset-inline-end:22px;width:min(390px,calc(100vw - 28px));height:min(560px,calc(100vh - 120px));display:none;flex-direction:column;overflow:hidden;background:#120826;color:#f5efff;border:1px solid rgba(236,72,153,.4);border-radius:20px;box-shadow:0 24px 64px rgba(0,0,0,.5);font-family:inherit;text-align:start}
    .wv-ai-panel.is-open{display:flex}.wv-ai-head{display:flex;gap:10px;padding:16px;background:linear-gradient(135deg,rgba(236,72,153,.2),rgba(124,58,237,.25));border-bottom:1px solid rgba(236,72,153,.3)}
    .wv-ai-title{font-weight:900;font-size:15px}.wv-ai-subtitle{margin-top:2px;color:#e2d5ff;font-size:12px;line-height:1.45}
    .wv-ai-close{margin-inline-start:auto;width:29px;height:29px;border:1px solid rgba(255,255,255,.3);border-radius:8px;background:transparent;color:#fff;cursor:pointer}
    .wv-ai-messages{display:flex;flex:1;flex-direction:column;gap:10px;overflow:auto;padding:14px}
    .wv-ai-message{max-width:86%;padding:10px 12px;border-radius:13px;white-space:pre-wrap;overflow-wrap:anywhere;font-size:13px;line-height:1.65}
    .wv-ai-message.assistant{align-self:flex-start;background:#1e1140;border:1px solid rgba(236,72,153,.25)}
    .wv-ai-message.user{align-self:flex-end;background:#ec4899;color:#fff}
    .wv-ai-message.status{align-self:center;background:rgba(255,190,75,.12);color:#ffe4ab;font-size:12px}
    .wv-ai-chips{display:flex;flex-wrap:wrap;gap:6px;padding:10px 12px 0;background:#0d0620}
    .wv-ai-chip{border:1px solid rgba(236,72,153,.5);background:rgba(236,72,153,.1);color:#f5efff;border-radius:999px;padding:6px 10px;font:inherit;font-size:12px;cursor:pointer}
    .wv-ai-form{display:flex;gap:8px;padding:12px;border-top:1px solid rgba(236,72,153,.3);background:#0d0620}
    .wv-ai-input{min-width:0;flex:1;padding:10px 11px;border:1px solid rgba(236,72,153,.4);border-radius:10px;background:#1a0f38;color:#fff;font:inherit;font-size:16px;outline:none}
    .wv-ai-send{padding:9px 12px;border:0;border-radius:10px;background:#ec4899;color:#fff;font:inherit;font-weight:800;cursor:pointer}
    .wv-ai-send:disabled,.wv-ai-input:disabled{opacity:.58;cursor:not-allowed}
    @media(max-width:768px){.wv-ai-toggle{bottom:calc(14px + env(safe-area-inset-bottom));inset-inline-end:14px;width:52px;height:52px;font-size:22px}.wv-ai-panel{bottom:calc(76px + env(safe-area-inset-bottom));inset-inline-end:12px;height:min(520px,calc(100dvh - 110px))}html.wv-has-sticky-cta .wv-ai-toggle{bottom:calc(70px + env(safe-area-inset-bottom))}html.wv-has-sticky-cta .wv-ai-panel{bottom:calc(132px + env(safe-area-inset-bottom));height:min(520px,calc(100dvh - 166px))}}
    /* weaver-assistant-after-hero-20261228: on touch <=1200px the floating toggle stays hidden above the fold so it never covers hero CTA/content; it appears after scrolling past the hero (or when opened from an in-page button). */
    @media(max-width:1200px) and (pointer:coarse){.wv-ai-toggle{opacity:0;pointer-events:none;transform:translateY(12px);transition:opacity .25s,transform .25s}html.wv-past-hero .wv-ai-toggle,html.wv-ai-open .wv-ai-toggle{opacity:1;pointer-events:auto;transform:none}html.wv-has-sticky-cta .wv-ai-toggle{bottom:calc(70px + env(safe-area-inset-bottom))}html.wv-has-sticky-cta .wv-ai-panel{bottom:calc(132px + env(safe-area-inset-bottom));height:min(520px,calc(100dvh - 166px))}}`;
  document.head.appendChild(style);

  const toggle = document.createElement('button');
  try{if(document.querySelector('.sticky-mobile-cta'))document.documentElement.classList.add('wv-has-sticky-cta');}catch(e){}
  toggle.className = 'wv-ai-toggle'; toggle.type = 'button';
  toggle.setAttribute('aria-label', text.open); toggle.textContent = '💬';

  const panel = document.createElement('section');
  panel.className = 'wv-ai-panel'; panel.setAttribute('aria-label', text.title);
  panel.innerHTML = `
    <div class="wv-ai-head"><div><div class="wv-ai-title"></div><div class="wv-ai-subtitle"></div></div>
    <button class="wv-ai-close" type="button" aria-label="${text.close}">×</button></div>
    <div class="wv-ai-messages" aria-live="polite"></div>
    <div class="wv-ai-chips">${text.chips.map((q) => `<button class="wv-ai-chip" type="button">${q}</button>`).join('')}</div>
    <form class="wv-ai-form"><input class="wv-ai-input" maxlength="1400" autocomplete="off"><button class="wv-ai-send" type="submit"></button></form>`;
  panel.querySelector('.wv-ai-title').textContent = text.title;
  panel.querySelector('.wv-ai-subtitle').textContent = text.subtitle;
  panel.querySelector('.wv-ai-input').placeholder = text.placeholder;
  panel.querySelector('.wv-ai-send').textContent = text.send;
  document.body.append(panel, toggle);

  const messages = panel.querySelector('.wv-ai-messages');
  const form = panel.querySelector('.wv-ai-form');
  const input = panel.querySelector('.wv-ai-input');
  const send = panel.querySelector('.wv-ai-send');
  function applyAssistantLang() {
    ar = (document.documentElement.lang || 'ar').startsWith('ar');
    text = ar ? TEXTS.ar : TEXTS.en;
    toggle.setAttribute('aria-label', text.open);
    panel.setAttribute('aria-label', text.title);
    panel.querySelector('.wv-ai-title').textContent = text.title;
    panel.querySelector('.wv-ai-subtitle').textContent = text.subtitle;
    panel.querySelector('.wv-ai-close').setAttribute('aria-label', text.close);
    input.placeholder = text.placeholder;
    send.textContent = text.send;
    panel.querySelectorAll('.wv-ai-chip').forEach((chip, i) => { chip.textContent = text.chips[i] || chip.textContent; });
  }
  try { new MutationObserver(applyAssistantLang).observe(document.documentElement, { attributes: true, attributeFilter: ['lang'] }); } catch {}
  let history = [];
  try { history = JSON.parse(localStorage.getItem('weaver-ai-chat-v1') || '[]').filter(m=>!m.lang||m.lang===(ar?'ar':'en')).slice(-12); } catch { history = []; }

  function addMessage(role, content, extra = '') {
    const el = document.createElement('div');
    el.className = `wv-ai-message ${role}${extra ? ` ${extra}` : ''}`;
    el.textContent = content;
    messages.appendChild(el);
    messages.scrollTop = messages.scrollHeight;
    return el;
  }
  if (!history.length) addMessage('assistant', text.greeting);
  else history.forEach((m) => addMessage(m.role, m.content));

  try{var _hero=document.querySelector('.hero');if(_hero&&'IntersectionObserver' in window){new IntersectionObserver(function(es){es.forEach(function(e){document.documentElement.classList.toggle('wv-past-hero',!e.isIntersecting&&e.boundingClientRect.top<0);});},{threshold:0}).observe(_hero);}else{var _onScroll=function(){document.documentElement.classList.toggle('wv-past-hero',window.scrollY>520);};window.addEventListener('scroll',_onScroll,{passive:true});_onScroll();}}catch(e){}
  toggle.addEventListener('click', () => { panel.classList.toggle('is-open'); document.documentElement.classList.toggle('wv-ai-open',panel.classList.contains('is-open')); if (panel.classList.contains('is-open')) input.focus(); });
  panel.querySelector('.wv-ai-close').addEventListener('click', () => panel.classList.remove('is-open'));
  panel.querySelectorAll('.wv-ai-chip').forEach((chip) => chip.addEventListener('click', () => { input.value = chip.textContent; form.requestSubmit(); }));

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    const question = input.value.trim();
    if (!question) return;
    input.value = '';
    addMessage('user', question);
    const prior = history.slice(-6);
    history.push({ role: 'user', content: question, lang: ar?'ar':'en' });
    input.disabled = send.disabled = true;
    const pending = addMessage('assistant', text.loading, 'status');
    let answer; const oneSentence=/one sentence|single sentence|جملة واحدة|بجملة/i.test(question); const trim1=a=>{if(!oneSentence)return a;const m=String(a).match(/^[^.!؟?\n]+[.!؟?]?/);return m?m[0].trim():a;};
    // Offers/prices/ordering are answered locally: deterministic and honest
    // (the shared AI fallback has claimed PayPal buttons / 1-hour delivery).
    if (/عرض|عروض|سعر|أسعار|شراء|دفع|paypal|واتساب|offer|price|buy|pay|order|طلب|اشتراك|استرداد|refund|subscription|cancel|إلغاء/i.test(question)) {
      answer = trim1(localAnswer(question));
      pending.remove();
      history.push({ role: 'assistant', content: answer, lang: ar?'ar':'en' });
      try { localStorage.setItem('weaver-ai-chat-v1', JSON.stringify(history.slice(-12))); } catch { /* optional */ }
      addMessage('assistant', answer);
      input.disabled = send.disabled = false;
      input.focus();
      return;
    }
    try {
      const response = await fetch('https://mindweave.store/api/assistant', {
        method: 'POST',
        signal: AbortSignal.timeout(20000),
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: oneSentence?question+' Answer in exactly one sentence.':question, language: ar ? 'ar' : 'en', site: 'weaver', history: prior }),
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok || !data.answer) throw new Error('unavailable');
      answer = trim1(data.answer);
    } catch {
      answer = trim1(localAnswer(question));
    }
    pending.remove();
    history.push({ role: 'assistant', content: answer, lang: ar?'ar':'en' });
    try { localStorage.setItem('weaver-ai-chat-v1', JSON.stringify(history.slice(-12))); } catch { /* optional */ }
    addMessage('assistant', answer);
    input.disabled = send.disabled = false;
    input.focus();
  });
})();
