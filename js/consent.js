/* Analytics consent — NO popup/banner on load.
   Cloudflare Web Analytics is cookieless (no cookies, no fingerprinting,
   aggregate counts only) and loads by default so visit counts are not
   consent-skewed. Google Analytics stays OFF (not loaded, no analytics
   cookies) until the visitor explicitly agrees via the small
   "Privacy settings" footer link. Rejecting is one click and never
   blocks content. */
(function () {
  var script = document.currentScript;
  var GA_ID = (script && script.getAttribute('data-ga-id')) || 'G-0KEHTRWRYB';

  /* Cloudflare Web Analytics (cookieless): aggregate page-view/visit counts
     only; no cookies, no localStorage, no fingerprinting, no individual
     tracking (per Cloudflare). Loads by default so counts are not
     consent-skewed; Google Analytics below stays consent-only.
     The beacon token is public by design (visible in page source), it is
     NOT an API secret. */
  var KEY = 'analytics_consent_' + location.hostname;
  var choice = null;
  try { choice = localStorage.getItem(KEY); } catch (e) {}
  if (!choice) { try { choice = localStorage.getItem('fable_ga_consent'); } catch (e) {} }
  function consentGranted() {
    try { return localStorage.getItem(KEY) === 'granted'; }
    catch (e) { return choice === 'granted'; }
  }
  var CF_BEACON_TOKEN = '0ea9940843944ceb983bf851381446ba';
  function loadCookieless() {
    if (choice === 'denied') return;  // beacon respects withdrawal
    if (!CF_BEACON_TOKEN || CF_BEACON_TOKEN.indexOf('__CF_') === 0) return;
    if (document.querySelector('script[src*="cloudflareinsights.com/beacon"]')) return;
    var cf = document.createElement('script');
    cf.type = 'module';
    cf.defer = true;
    cf.src = 'https://static.cloudflareinsights.com/beacon.min.js';
    cf.setAttribute('data-cf-beacon', JSON.stringify({ token: CF_BEACON_TOKEN }));
    (document.head || document.documentElement).appendChild(cf);
  }
  loadCookieless();
  window.dataLayer = window.dataLayer || [];
  window.gtag = window.gtag || function () { window.dataLayer.push(arguments); };
  window.gtag('consent', 'default', {
    ad_storage: 'denied', ad_user_data: 'denied', ad_personalization: 'denied',
    analytics_storage: 'denied', wait_for_update: 500
  });
  // Site icon for pages that do not declare one (avoids /favicon.ico 404).
  try {
    if (!document.querySelector('link[rel~="icon"]')) {
      var fav = document.createElement('link');
      fav.rel = 'icon'; fav.type = 'image/svg+xml'; fav.href = '/favicon.svg';
      (document.head || document.documentElement).appendChild(fav);
    }
  } catch (e) {}
  function deleteGaCookies() {
    var names = ['_ga', '_gid', '_ga_' + GA_ID.replace(/^G-/, '')];
    try {
      document.cookie.split(';').forEach(function (part) {
        var name = part.split('=')[0].trim();
        if (/^_ga(_.*)?$|^_gid$|^_gat/.test(name) && names.indexOf(name) < 0) names.push(name);
      });
    } catch (e) {}
    var host = location.hostname, domains = ['', host, '.' + host];
    var parts = host.split('.');
    for (var i = 1; i < parts.length - 1; i++) {
      var parent = parts.slice(i).join('.');
      domains.push(parent, '.' + parent);
    }
    names.forEach(function (name) {
      domains.forEach(function (domain) {
        document.cookie = name + '=; expires=Thu, 01 Jan 1970 00:00:00 GMT; max-age=0; path=/' +
          (domain ? '; domain=' + domain : '') + '; SameSite=Lax';
      });
    });
  }
  function withdrawConsent() {
    // Immediate: stop GA, delete its cookies, drop the beacon script.
    try { localStorage.setItem(KEY, 'denied'); } catch (e) {}
    choice = 'denied';
    try {
      window.gtag('consent', 'update', {
        ad_storage: 'denied', ad_user_data: 'denied',
        ad_personalization: 'denied', analytics_storage: 'denied'
      });
    } catch (e) {}
    window['ga-disable-' + GA_ID] = true;
    window.__analyticsLoaded = false;
    deleteGaCookies();
    var cf = document.querySelector('script[src*="cloudflareinsights.com/beacon"]');
    if (cf) cf.remove();
  }
  if (choice === 'denied') window['ga-disable-' + GA_ID] = true;
  function loadGA() {
    if (!consentGranted() || window.__analyticsLoaded) return;
    window['ga-disable-' + GA_ID] = false;
    window.__analyticsLoaded = true;
    window.gtag('consent', 'update', { analytics_storage: 'granted' });
    var s = document.createElement('script');
    s.async = true;
    s.src = 'https://www.googletagmanager.com/gtag/js?id=' + GA_ID;
    document.head.appendChild(s);
    window.gtag('js', new Date());
    window.gtag('config', GA_ID, window.wnwGaConfig ? window.wnwGaConfig({ anonymize_ip: true }) : { anonymize_ip: true });
    if (window.__wnwRecheckOfferView) window.__wnwRecheckOfferView();
  }
  if (choice === 'granted') loadGA();
  function isAr() { return (document.documentElement.lang || 'ar').indexOf('ar') === 0; }
  function openDialog() {
    if (document.getElementById('analytics-consent-dialog')) return;
    var ar = isAr();
    var d = document.createElement('div');
    d.id = 'analytics-consent-dialog';
    d.setAttribute('role', 'dialog');
    d.setAttribute('aria-label', ar ? 'إعدادات قياس الزيارات' : 'Analytics settings');
    d.style.cssText = 'position:fixed;inset-inline:12px;bottom:' + ((window.innerWidth <= 768 || (window.innerWidth <= 1200 && window.matchMedia('(pointer:coarse)').matches)) ? '104px' : '12px') + ';z-index:10001;max-height:calc(100dvh - 124px);overflow:auto;max-width:520px;margin:auto;background:#1b1035;color:#fff;border:2px solid #7c3aed;border-radius:16px;padding:14px 16px;font-family:system-ui,sans-serif;font-size:15px;line-height:1.6;box-shadow:0 8px 30px rgba(0,0,0,.45)';
    d.innerHTML = '<strong>' + (ar ? 'قياس الزيارات (اختياري)' : 'Visit measurement (optional)') + '</strong> ' +
      (ar ? 'نستعمل Google Analytics لقياس الزيارات بشكل مجمّع فقط إذا وافقتم، وبلا موافقة لا يُحمَّل أبداً. عدّاد Cloudflare Web Analytics يعمل بدون كوكيز وبدون تتبع فردي لأعداد مجمّعة فقط. الرفض لا يحجب أي محتوى. '
          : 'We use Google Analytics for aggregate visit counts only if you agree; without consent it is never loaded. Cloudflare Web Analytics counts aggregate visits cookielessly, with no individual tracking. Refusing never blocks content. ') +
      '<div style="display:flex;gap:10px;margin-top:10px;flex-wrap:wrap">' +
      '<button id="analytics-consent-yes" style="flex:1;min-height:44px;border:0;border-radius:12px;background:#7c3aed;color:#fff;font-size:16px;cursor:pointer">' + (ar ? 'أوافق' : 'I agree') + '</button>' +
      '<button id="analytics-consent-no" style="flex:1;min-height:44px;border:2px solid #fff;border-radius:12px;background:transparent;color:#fff;font-size:16px;cursor:pointer">' + (ar ? 'لا، شكراً' : 'No thanks') + '</button></div>';
    document.body.appendChild(d);
    document.getElementById('analytics-consent-yes').onclick = function () {
      try { localStorage.setItem(KEY, 'granted'); } catch (e) {}
      choice = 'granted';
      d.remove(); loadCookieless(); loadGA();
    };
    document.getElementById('analytics-consent-no').onclick = function () {
      withdrawConsent();
      d.remove();
    };
  }
  window.openAnalyticsConsent = openDialog;
  function addSettingsLink() {
    if (document.getElementById('analytics-consent-link')) return;
    var ar = isAr();
    var a = document.createElement('a');
    a.id = 'analytics-consent-link';
    a.href = '#analytics-consent';
    a.textContent = ar ? 'إعدادات الخصوصية والقياس' : 'Privacy & analytics settings';
    try { new MutationObserver(function(){ var nowAr=isAr(); a.textContent = nowAr ? 'إعدادات الخصوصية والقياس' : 'Privacy & analytics settings'; }).observe(document.documentElement,{attributes:true,attributeFilter:['lang']}); } catch(e) {}
    a.style.cssText = 'display:inline-block;margin:8px;font-size:13px;opacity:.85;text-decoration:underline;cursor:pointer';
    a.onclick = function (ev) { ev.preventDefault(); openDialog(); };
    var host = document.querySelector('footer') || document.body;
    host.appendChild(a);
    if (location.hash === '#analytics-consent') openDialog();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', addSettingsLink);
  else addSettingsLink();
  /* Conversion events (only after analytics consent loaded GA; consent is
     rechecked on every event, so withdrawal stops them in the same load).
     Funnel definitions (2026-12-28):
     - dream_analysis_start: analysis actually begins on /app/analyze.html
       with a non-empty dream (Analyze button, example chip, or a pending
       dream auto-run). NOT a CTA click towards the analyzer (that stays
       the legacy interpret_start), and never on an empty submit.
     - dream_analysis_result: a result was successfully rendered on that
       page (local dictionary result, or backend result / its local
       fallback). Fired by the analyze page only after rendering.
     - offer_view: a paid-report offer first enters the viewport on this
       page load (once per page load): a [data-paid-order] order button,
       #paid-offer / #pricing / #paidAfterResult section, or a WhatsApp
       order link (wa.me/<number>) / Gumroad / PayPal link. If consent is
       granted after it became visible, it fires at grant time.
     - checkout_click: click on a real order/payment link only: WhatsApp
       order link wa.me/<number> (share links wa.me/?text= excluded),
       Gumroad, PayPal or Stripe checkout, or [data-paid-order] /
       [data-checkout]. Intent only, never a purchase.
     Legacy events (interpret_start, whatsapp_click, paid_order_intent,
     purchase_click, free_sample_click, sample_pdf_download) are kept for
     continuity. New funnel events carry ONLY platform, page_path and
     utm_* session values: no dream text, no PII, no link URLs. */
  var lastEventAt = {};
  function fireOnce(name, params) {
    var key = name + '|' + (params.offer || params.link_url || location.pathname);
    var now = Date.now();
    if (lastEventAt[key] && now - lastEventAt[key] < 1500) return false;
    lastEventAt[key] = now;
    window.gtag('event', name, params);
    return true;
  }
  function funnelParams() {
    var params = { platform: 'weaver', page_path: location.pathname };
    try {
      var stored = JSON.parse(sessionStorage.getItem('wnw_utm') || '{}');
      var q = new URLSearchParams(location.search);
      ['utm_source', 'utm_medium', 'utm_campaign', 'utm_content', 'utm_term'].forEach(function (k) {
        var v = q.get(k) || stored[k];
        if (v) params[k] = String(v).toLowerCase().slice(0, 100);
      });
    } catch (e) {}
    return params;
  }
  var FUNNEL_EVENTS = {
    dream_analysis_start: 1, dream_analysis_result: 1,
    offer_view: 1, checkout_click: 1
  };
  window.wnwTrackEvent = function (name) {
    if (!FUNNEL_EVENTS[name]) return false;
    if (!consentGranted() || !window.__analyticsLoaded || typeof window.gtag !== 'function') return false;
    return fireOnce(name, funnelParams());
  };
  function isCheckoutHref(h) {
    return /wa\.me\/\d/i.test(h) || /gumroad\.com\//i.test(h) ||
      /paypal\.com\//i.test(h) || /checkout\.stripe\.com\//i.test(h) ||
      /buy\.stripe\.com\//i.test(h);
  }
  /* offer_view impression observer */
  var offerSeenVisible = false, offerViewFired = false;
  function tryOfferView() {
    if (offerViewFired || !offerSeenVisible) return;
    if (window.wnwTrackEvent('offer_view')) offerViewFired = true;
  }
  window.__wnwRecheckOfferView = tryOfferView;
  var offerIo = null, offerWatched = (typeof WeakSet !== 'undefined') ? new WeakSet() : null;
  function watchOffers() {
    if (offerViewFired) return;
    var selector = '[data-paid-order],[data-checkout],#paid-offer,#pricing,#paidAfterResult,' +
      'a[href*="gumroad.com/"],a[href*="paypal.com/"],a[href*="checkout.stripe.com/"]';
    var els = Array.prototype.slice.call(document.querySelectorAll(selector));
    document.querySelectorAll('a[href*="wa.me/"]').forEach(function (a) {
      if (/wa\.me\/\d/i.test(a.href || '')) els.push(a);  // order link, not share
    });
    els = els.filter(function (el) {
      if (offerWatched && offerWatched.has(el)) return false;
      if (offerWatched) offerWatched.add(el);
      return true;
    });
    if (!els.length) return;
    if (!('IntersectionObserver' in window)) {
      // No IO: count as seen only if an offer is actually in the viewport now.
      var vh = window.innerHeight || 0;
      if (els.some(function (el) {
        var r = el.getBoundingClientRect();
        return r.bottom > 0 && r.top < vh && r.width > 0 && r.height > 0;
      })) { offerSeenVisible = true; tryOfferView(); }
      return;
    }
    if (!offerIo) {
      offerIo = new IntersectionObserver(function (entries) {
        entries.forEach(function (en) {
          if (en.isIntersecting) { offerSeenVisible = true; tryOfferView(); }
        });
        if (offerViewFired && offerIo) { offerIo.disconnect(); offerIo = null; }
      }, { threshold: 0.01 });
    }
    els.forEach(function (el) { offerIo.observe(el); });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', watchOffers);
  else watchOffers();
  // Offers injected/shown later (article template, #paidAfterResult unhide):
  try {
    var offerMo = new MutationObserver(function () { if (!offerViewFired) watchOffers(); });
    var startMo = function () {
      if (document.body) offerMo.observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['style', 'class'] });
    };
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', startMo);
    else startMo();
  } catch (e) {}
  document.addEventListener('click', function (e) {
    if (!consentGranted() || !window.__analyticsLoaded || typeof window.gtag !== 'function') return;  // recheck consent on every event
    var t = e.target.closest && e.target.closest('a[href],button,[data-interpret-start]');
    if (!t) return;
    var h = t.href || '';
    var base = { platform: 'weaver', page_path: location.pathname };
    if (/\/app\/analyze(?:\.html)?(?:[?#]|$)/.test(h) || t.id === 'analyzeBtn' ||
        (t.hasAttribute && t.hasAttribute('data-interpret-start')) ||
        (/\/app\/analyze/.test(location.pathname) && t.classList && t.classList.contains('chip'))) {
      fireOnce('interpret_start', base);
    }
    if (/wa\.me\//i.test(h)) {
      fireOnce('whatsapp_click', Object.assign({}, base, { offer: t.getAttribute('data-paid-order') || 'general' }));
      if (t.getAttribute('data-paid-order')) {
        fireOnce('paid_order_intent', Object.assign({}, base, {
          offer: t.getAttribute('data-paid-order'),
          value: parseFloat(t.getAttribute('data-price')) || undefined,
          currency: 'EUR'
        }));
      }
    }
    if (t.hasAttribute && t.hasAttribute('data-sample-pdf')) fireOnce('sample_pdf_download', base);
    if (isCheckoutHref(h) || (t.hasAttribute && (t.hasAttribute('data-paid-order') || t.hasAttribute('data-checkout')))) {
      window.wnwTrackEvent('checkout_click');
    }
    var ev = /gumroad\.com\//i.test(h) ? 'purchase_click'
      : (/free-sample/i.test(h) ? 'free_sample_click' : null);
    if (ev) fireOnce(ev, Object.assign({}, base, { link_url: h.slice(0, 120) }));
  }, true);
})();

/* GA measurement standard 2026-12-22: one qualified lead event.
   qualify_lead fires ONLY after a consented email signup is stored
   successfully by the server (subscribe_to_newsletter or /api/subscribe).
   It never fires on click/submit attempt. Fable additionally requires the
   parents-only checkbox in its form before that request is sent.
   Internal QA: open any page once with ?ga_internal=1 (and ?ga_internal=0
   to clear); GA config then carries traffic_type=internal for the GA4
   Internal Traffic data filter. UTM values are captured for the session
   and attached to the lead event without any email/PII. */
(function () {
  var PLATFORM = 'weaver';
  try {
    var q = new URLSearchParams(location.search);
    if (q.get('ga_internal') === '1') localStorage.setItem('wnw_internal_traffic', '1');
    if (q.get('ga_internal') === '0') localStorage.removeItem('wnw_internal_traffic');
    var utm = {};
    ['utm_source','utm_medium','utm_campaign','utm_content','utm_term'].forEach(function (k) {
      var v = q.get(k); if (v) utm[k] = String(v).toLowerCase().slice(0, 100);
    });
    if (Object.keys(utm).length) sessionStorage.setItem('wnw_utm', JSON.stringify(utm));
  } catch (e) {}
  window.wnwInternalTraffic = function () {
    try { return localStorage.getItem('wnw_internal_traffic') === '1' || /^(localhost|127\.0\.0\.1)$/.test(location.hostname); }
    catch (e) { return false; }
  };
  window.wnwGaConfig = function (extra) {
    var cfg = extra || {};
    if (window.wnwInternalTraffic()) cfg.traffic_type = 'internal';
    try { if (new URLSearchParams(location.search).get('ga_debug') === '1') cfg.debug_mode = true; } catch (e) {}
    return cfg;
  };
  var lastLeadAt = 0;
  window.wnwQualifyLead = function (leadType, qualification) {
    var now = Date.now();
    if (now - lastLeadAt < 30000) return false;
    if (typeof window.gtag !== 'function') return false;
    var consent = null;
    try { consent = localStorage.getItem('analytics_consent_' + location.hostname) || localStorage.getItem('neo_measurement_consent') || localStorage.getItem('fable_ga_consent'); } catch (e) {}
    if (consent !== 'granted') return false;  // recheck: loaded GA never overrides withdrawal
    lastLeadAt = now;
    var utm = {};
    try { utm = JSON.parse(sessionStorage.getItem('wnw_utm') || '{}'); } catch (e) {}
    var params = Object.assign({}, utm, {
      platform: PLATFORM,
      lead_type: leadType || 'email_signup',
      qualification: qualification || 'successful_consented_signup',
      page_path: location.pathname,
      transport_type: 'beacon'
    });
    if (window.wnwInternalTraffic()) params.traffic_type = 'internal';
    window.gtag('event', 'newsletter_signup', params);
    window.gtag('event', 'generate_lead', params);
    window.gtag('event', 'qualify_lead', params);
    return true;
  };
  if (!window.__wnwLeadFetchWrapped && typeof window.fetch === 'function') {
    window.__wnwLeadFetchWrapped = true;
    var originalFetch = window.fetch.bind(window);
    window.fetch = function (input, init) {
      var url = '';
      try { url = typeof input === 'string' ? input : (input && input.url) || ''; } catch (e) {}
      var isLead = /subscribe_to_newsletter|\/api\/subscribe(?:\?|$)/.test(url);
      return originalFetch(input, init).then(function (response) {
        if (isLead && response && response.ok) {
          window.wnwQualifyLead('email_signup', PLATFORM === 'fable' ? 'parent_confirmed_consented_signup' : 'successful_consented_signup');
        }
        return response;
      });
    };
  }
})();
