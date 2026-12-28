/* Weaver shared app helpers: one language key, one dream journal, private
   dream handoff between pages (never in the URL). Plain browser JS, no deps. */
(function () {
  'use strict';

  var LANG_KEY = 'weaver_lang';
  var LEGACY_LANG_KEYS = ['weaver-lang', 'mw_lang'];
  var JOURNAL_KEY = 'weaver_journal';
  var LEGACY_JOURNAL_KEY = 'weaver-journal';
  var PENDING_KEY = 'weaver_pending_dream';
  var JOURNAL_CAP = 200;

  /* ---- Overflow guard (phone/tablet/desktop): no sideways scroll ---- */
  try {
    var guardStyle = document.createElement('style');
    guardStyle.textContent = 'html,body{overflow-x:clip}img,video,iframe{max-width:100%}img{height:auto}';
    (document.head || document.documentElement).appendChild(guardStyle);
  } catch (e) { /* non-fatal */ }

  /* QA 2026-12-22: app/login/register pages also get consent + assistant. */
  try {
    if (!document.querySelector('script[src*="/js/consent.js"]')) {
      var cs = document.createElement('script'); cs.src = '/js/consent.js';
      cs.setAttribute('data-ga-id', 'G-0KEHTRWRYB');
      (document.head || document.documentElement).appendChild(cs);
    }
    if (!document.querySelector('script[src*="customer-assistant"]') && !window.__weaverAssistantLoaded) {
      var as = document.createElement('script'); as.src = '/js/customer-assistant.js?v=20261228b'; as.defer = true;
      (document.head || document.documentElement).appendChild(as);
    }
  } catch (e) { /* non-fatal */ }

  function storeGet(key) {
    try { return window.localStorage.getItem(key); } catch (e) { return null; }
  }
  function storeSet(key, value) {
    try { window.localStorage.setItem(key, value); return true; } catch (e) { return false; }
  }
  function storeRemove(key) {
    try { window.localStorage.removeItem(key); } catch (e) {}
  }

  /* ---- Language: canonical key weaver_lang, migrated from older keys ---- */
  function getLang() {
    try { var q = new URLSearchParams(window.location.search).get('lang'); if (q === 'ar' || q === 'en') { storeSet(LANG_KEY, q); return q; } } catch (e) {}
    var lang = storeGet(LANG_KEY);
    if (lang !== 'ar' && lang !== 'en') {
      for (var i = 0; i < LEGACY_LANG_KEYS.length; i++) {
        var legacy = storeGet(LEGACY_LANG_KEYS[i]);
        if (legacy === 'ar' || legacy === 'en') { lang = legacy; break; }
      }
    }
    if (lang !== 'ar' && lang !== 'en') lang = 'ar';
    storeSet(LANG_KEY, lang);
    LEGACY_LANG_KEYS.forEach(storeRemove);
    return lang;
  }
  function setLang(lang) {
    if (lang !== 'ar' && lang !== 'en') lang = 'ar';
    storeSet(LANG_KEY, lang);
    LEGACY_LANG_KEYS.forEach(storeRemove);
    return lang;
  }

  /* ---- Dates: always the visitor's local calendar day, never UTC slice ---- */
  function localDateString(date) {
    var d = date instanceof Date ? date : new Date();
    function pad(n) { return (n < 10 ? '0' : '') + n; }
    return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
  }
  function formatEntryDate(entry, lang) {
    var raw = entry && (entry.ts || entry.date || entry.d);
    var d = raw ? new Date(raw) : null;
    if (d && !isNaN(d.getTime())) {
      try {
        return d.toLocaleDateString(lang === 'ar' ? 'ar' : 'en-GB',
          { year: 'numeric', month: 'short', day: 'numeric' });
      } catch (e) { /* fall through */ }
    }
    return (entry && (entry.date || entry.d)) || '';
  }

  function escapeHtml(value) {
    return String(value == null ? '' : value).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  /* ---- Journal: canonical weaver_journal [{date, ts, dream, source}].
     Legacy dream-symbols entries ({d, t} under weaver-journal) are merged
     in once and the legacy key removed, so every page sees the same list. ---- */
  function parseList(raw) {
    try {
      var parsed = JSON.parse(raw || '[]');
      return Array.isArray(parsed) ? parsed : [];
    } catch (e) { return []; }
  }
  function normalise(entry) {
    if (!entry || typeof entry !== 'object') return null;
    var dream = typeof entry.dream === 'string' ? entry.dream
      : (typeof entry.t === 'string' ? entry.t : '');
    dream = dream.trim();
    if (!dream) return null;
    var ts = entry.ts || entry.d || '';
    var date = typeof entry.date === 'string' && entry.date ? entry.date : '';
    if (!date && ts) {
      var parsed = new Date(ts);
      if (!isNaN(parsed.getTime())) date = localDateString(parsed);
    }
    return { date: date, ts: ts, dream: dream, source: entry.source || '' };
  }
  function loadJournal() {
    var entries = parseList(storeGet(JOURNAL_KEY)).map(normalise).filter(Boolean);
    var legacyRaw = storeGet(LEGACY_JOURNAL_KEY);
    if (legacyRaw) {
      var seen = {};
      entries.forEach(function (e) { seen[e.date + '|' + e.dream] = true; });
      parseList(legacyRaw).map(normalise).filter(Boolean).forEach(function (e) {
        var key = e.date + '|' + e.dream;
        if (!seen[key]) { entries.push(e); seen[key] = true; }
      });
      entries.sort(function (a, b) {
        return String(b.ts || b.date).localeCompare(String(a.ts || a.date));
      });
      if (saveJournal(entries)) storeRemove(LEGACY_JOURNAL_KEY);
    }
    return entries;
  }
  function saveJournal(entries) {
    return storeSet(JOURNAL_KEY, JSON.stringify(entries.slice(0, JOURNAL_CAP)));
  }
  function addToJournal(dream, source) {
    var text = String(dream || '').trim();
    if (!text) return null;
    var now = new Date();
    var entry = {
      date: localDateString(now),
      ts: now.toISOString(),
      dream: text,
      source: source || ''
    };
    var entries = loadJournal();
    entries.unshift(entry);
    return saveJournal(entries) ? entry : null;
  }
  function removeFromJournal(index, lang) {
    var entries = loadJournal();
    if (index < 0 || index >= entries.length) return false;
    var question = lang === 'ar'
      ? 'حذف هذا الحلم من دفترك نهائياً؟ لا يمكن التراجع.'
      : 'Delete this dream from your journal permanently? This cannot be undone.';
    if (!window.confirm(question)) return false;
    entries.splice(index, 1);
    saveJournal(entries);
    return true;
  }
  function clearJournal() {
    saveJournal([]);
    storeRemove(LEGACY_JOURNAL_KEY);
  }

  /* ---- Private handoff: dream text travels in sessionStorage, not the URL ---- */
  function stashPendingDream(text) {
    try {
      window.sessionStorage.setItem(PENDING_KEY, String(text || '').slice(0, 5000));
      return true;
    } catch (e) { return false; }
  }
  function takePendingDream() {
    var text = '';
    try {
      text = window.sessionStorage.getItem(PENDING_KEY) || '';
      window.sessionStorage.removeItem(PENDING_KEY);
    } catch (e) {}
    /* Legacy links carried ?text=<dream>. Honour one once, then scrub the
       address bar so the dream does not stay in history/screenshots. */
    try {
      var url = new URL(window.location.href);
      var legacy = url.searchParams.get('text');
      if (legacy) {
        if (!text) text = legacy.slice(0, 5000);
        url.searchParams.delete('text');
        window.history.replaceState(null, '', url.pathname + url.search + url.hash);
      }
    } catch (e) {}
    return text;
  }

  window.WeaverApp = {
    getLang: getLang,
    setLang: setLang,
    localDateString: localDateString,
    formatEntryDate: formatEntryDate,
    escapeHtml: escapeHtml,
    loadJournal: loadJournal,
    saveJournal: saveJournal,
    addToJournal: addToJournal,
    removeFromJournal: removeFromJournal,
    clearJournal: clearJournal,
    stashPendingDream: stashPendingDream,
    takePendingDream: takePendingDream,
    JOURNAL_KEY: JOURNAL_KEY,
    LANG_KEY: LANG_KEY
  };

  /* Migrate language/journal keys as soon as any app page loads. */
  getLang();
  loadJournal();
})();
