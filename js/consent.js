/* Analytics consent — NO popup/banner on load.
   Google Analytics stays OFF (not loaded, no analytics cookies) until the
   visitor explicitly agrees via the small "Privacy settings" footer link.
   Rejecting is one click and never blocks content. */
(function () {
  var script = document.currentScript;
  var GA_ID = (script && script.getAttribute('data-ga-id')) || 'G-0KEHTRWRYB';
  var KEY = 'analytics_consent_' + location.hostname;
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
  var choice = null;
  try { choice = localStorage.getItem(KEY); } catch (e) {}
  // Migrate Fable's earlier key so a prior parent choice is honoured.
  if (!choice) { try { choice = localStorage.getItem('fable_ga_consent'); } catch (e) {} }
  function loadGA() {
    if (window.__analyticsLoaded) return;
    window.__analyticsLoaded = true;
    window.gtag('consent', 'update', { analytics_storage: 'granted' });
    var s = document.createElement('script');
    s.async = true;
    s.src = 'https://www.googletagmanager.com/gtag/js?id=' + GA_ID;
    document.head.appendChild(s);
    window.gtag('js', new Date());
    window.gtag('config', GA_ID, { anonymize_ip: true });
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
    d.style.cssText = 'position:fixed;inset-inline:12px;bottom:' + (window.innerWidth <= 768 ? '104px' : '12px') + ';z-index:10001;max-height:calc(100dvh - 124px);overflow:auto;max-width:520px;margin:auto;background:#1b1035;color:#fff;border:2px solid #7c3aed;border-radius:16px;padding:14px 16px;font-family:system-ui,sans-serif;font-size:15px;line-height:1.6;box-shadow:0 8px 30px rgba(0,0,0,.45)';
    d.innerHTML = '<strong>' + (ar ? 'قياس الزيارات (اختياري)' : 'Visit measurement (optional)') + '</strong> ' +
      (ar ? 'نستعمل Google Analytics لقياس الزيارات بشكل مجمّع فقط إذا وافقتم. بلا موافقة لا يُحمَّل القياس أبداً ولا تتأثر المنصة. '
          : 'We use Google Analytics for aggregate visit counts only if you agree. Without consent it is never loaded and the site works the same. ') +
      '<div style="display:flex;gap:10px;margin-top:10px;flex-wrap:wrap">' +
      '<button id="analytics-consent-yes" style="flex:1;min-height:44px;border:0;border-radius:12px;background:#7c3aed;color:#fff;font-size:16px;cursor:pointer">' + (ar ? 'أوافق' : 'I agree') + '</button>' +
      '<button id="analytics-consent-no" style="flex:1;min-height:44px;border:2px solid #fff;border-radius:12px;background:transparent;color:#fff;font-size:16px;cursor:pointer">' + (ar ? 'لا، شكراً' : 'No thanks') + '</button></div>';
    document.body.appendChild(d);
    document.getElementById('analytics-consent-yes').onclick = function () {
      try { localStorage.setItem(KEY, 'granted'); } catch (e) {}
      d.remove(); loadGA();
    };
    document.getElementById('analytics-consent-no').onclick = function () {
      try { localStorage.setItem(KEY, 'denied'); } catch (e) {}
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
  /* Conversion click events (only after analytics consent loaded GA) */
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href]');
    if (!a || !window.__analyticsLoaded || typeof window.gtag !== 'function') return;
    var h = a.href || '';
    var ev = /gumroad\.com\//i.test(h) ? 'purchase_click'
      : (/free-sample/i.test(h) ? 'free_sample_click'
      : (/paypal\.com/i.test(h) ? 'checkout_click' : null));
    if (ev) window.gtag('event', ev, { link_url: h.slice(0, 120), page_path: location.pathname });
  }, true);
})();
