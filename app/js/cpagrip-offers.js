(() => {
  'use strict';

  const slots = Array.from(document.querySelectorAll('[data-cpagrip-offers]'));
  if (!slots.length || window.__cpagripOffersStarted) return;
  window.__cpagripOffersStarted = true;

  const lang = (document.body?.dataset.lang || document.documentElement.lang || 'ar').split('-')[0].toLowerCase();
  const copy = {
    ar: { load: 'اعرض العروض المناسبة لبلدك', privacy: 'بالضغط، يرسل متصفحك طلبًا إلى CPAGrip مع بيانات تقنية مثل عنوان IP ونوع المتصفح لتحديد العروض المناسبة لموقعك. كما يُستخدم معرّف عشوائي غير شخصي لإسناد التحويلات، ولا يتضمن بريدك الإلكتروني أو هويتك.', loading: 'جارٍ تحميل العروض…', empty: 'لا توجد عروض متاحة حاليًا لهذا الموقع الجغرافي.', error: 'تعذّر تحميل العروض. أعد تحميل الصفحة وحاول مرة أخرى.', action: 'اعرف تفاصيل العرض', note: 'العرض من جهة خارجية وقد يتطلب تسجيلًا أو إكمال خطوات. راجع الشروط قبل المتابعة.', complete: 'تم تسجيل إكمال العرض بنجاح.' },
    en: { load: 'Show offers for my location', privacy: 'By clicking, your browser requests offers from CPAGrip. Technical data such as your IP address and browser type may be sent to match offers to your location. A random, non-personal ID is also used for conversion attribution; it does not contain your email address or identity.', loading: 'Loading offers…', empty: 'No offers are available for your location right now.', error: 'Offers could not be loaded. Reload the page and try again.', action: 'View offer details', note: 'Third-party offers may require registration or additional steps. Review the terms before continuing.', complete: 'Offer completion was recorded successfully.' },
    fr: { load: 'Afficher les offres pour ma région', privacy: 'En cliquant, votre navigateur demande des offres à CPAGrip. Des données techniques comme votre adresse IP et votre navigateur peuvent être envoyées pour adapter les offres à votre région. Un identifiant aléatoire et non personnel sert aussi à attribuer les conversions ; il ne contient ni votre adresse e-mail ni votre identité.', loading: 'Chargement des offres…', empty: 'Aucune offre n’est disponible pour votre région actuellement.', error: 'Impossible de charger les offres. Rechargez la page et réessayez.', action: 'Voir les détails', note: 'Les offres de tiers peuvent nécessiter une inscription ou d’autres étapes. Consultez les conditions avant de continuer.', complete: 'La réalisation de l’offre a bien été enregistrée.' },
    es: { load: 'Mostrar ofertas para mi ubicación', privacy: 'Al hacer clic, tu navegador solicita ofertas a CPAGrip. Se pueden enviar datos técnicos como tu IP y navegador para adaptar las ofertas a tu ubicación. También se usa un ID aleatorio y no personal para atribuir conversiones; no incluye tu correo electrónico ni tu identidad.', loading: 'Cargando ofertas…', empty: 'No hay ofertas disponibles para tu ubicación en este momento.', error: 'No se pudieron cargar las ofertas. Recarga la página e inténtalo de nuevo.', action: 'Ver detalles de la oferta', note: 'Las ofertas de terceros pueden requerir registro u otros pasos. Revisa las condiciones antes de continuar.', complete: 'La finalización de la oferta se registró correctamente.' }
  };
  const text = copy[lang] || copy.ar;
  const callbackName = 'cpagripOffersFeedCallback';
  const receiverBase = 'https://www.neo-pulse-hub.it.com/api/cpagrip';
  let requested = false;
  let resolved = false;
  let offersRendered = false;
  let registrationSucceeded = false;
  let pollingStarted = false;
  let pollAfter = 0;
  let pollDeadline = 0;
  let timer;
  let pollTimer;
  let script;

  function showMessage(message) {
    slots.forEach((slot) => {
      slot.setAttribute('aria-live', 'polite');
      slot.textContent = message;
    });
  }

  function createTrackingId() {
    const bytes = new Uint8Array(16);
    window.crypto.getRandomValues(bytes);
    return `adw_${Array.from(bytes, (byte) => byte.toString(16).padStart(2, '0')).join('')}`;
  }

  async function registerTrackingId(trackingId) {
    try {
      const url = new URL(`${receiverBase}/register`);
      url.searchParams.set('tracking_id', trackingId);
      const response = await fetch(url.toString(), {
        method: 'GET',
        cache: 'no-store',
        credentials: 'omit',
        mode: 'cors'
      });
      return response.ok;
    } catch {
      return false;
    }
  }

  function addCompletionNotice() {
    slots.forEach((slot) => {
      const notice = document.createElement('div');
      notice.className = 'cpagrip-completion-notice';
      notice.setAttribute('role', 'status');
      notice.setAttribute('aria-live', 'polite');
      notice.setAttribute('aria-atomic', 'true');
      notice.textContent = text.complete;
      slot.appendChild(notice);
    });
  }

  function sequenceOf(event) {
    const value = event && (event.seq ?? event.sequence);
    if (value === undefined || value === null || value === '') return null;
    const sequence = Number(value);
    return Number.isSafeInteger(sequence) && sequence >= 0 ? sequence : null;
  }

  function showReturnedEvents(payload) {
    const events = Array.isArray(payload) ? payload : (Array.isArray(payload?.events) ? payload.events : []);
    const orderedEvents = events.slice().sort((left, right) => {
      const leftSequence = sequenceOf(left);
      const rightSequence = sequenceOf(right);
      if (leftSequence === null) return rightSequence === null ? 0 : 1;
      if (rightSequence === null) return -1;
      return leftSequence - rightSequence;
    });
    orderedEvents.forEach((event) => {
      const sequence = sequenceOf(event);
      if (sequence !== null && sequence <= pollAfter) return;
      addCompletionNotice();
      if (sequence !== null) pollAfter = Math.max(pollAfter, sequence);
    });
  }

  async function pollStatus() {
    if (Date.now() >= pollDeadline) return;
    try {
      const url = new URL(`${receiverBase}/status`);
      url.searchParams.set('tracking_id', currentTrackingId);
      url.searchParams.set('after', String(pollAfter));
      const response = await fetch(url.toString(), {
        method: 'GET',
        cache: 'no-store',
        credentials: 'omit',
        mode: 'cors'
      });
      if (response.ok) showReturnedEvents(await response.json());
    } catch {
      // A transient status failure should not affect the already-rendered offers.
    }
    if (Date.now() < pollDeadline) pollTimer = window.setTimeout(pollStatus, 5000);
  }

  let currentTrackingId = null;

  function maybeStartPolling() {
    if (pollingStarted || !offersRendered || !registrationSucceeded || !currentTrackingId) return;
    pollingStarted = true;
    pollDeadline = Date.now() + 30 * 60 * 1000;
    pollStatus();
  }

  function safeOfferUrl(value) {
    try {
      const url = new URL(value);
      return url.protocol === 'https:' ? url.href : null;
    } catch {
      return null;
    }
  }

  function renderOffers(payload) {
    if (!payload || !Array.isArray(payload.offers)) {
      showMessage(text.error);
      return false;
    }
    const offers = payload.offers.filter((offer) => offer && safeOfferUrl(offer.offerlink));
    if (!offers.length) {
      showMessage(text.empty);
      return false;
    }
    slots.forEach((slot) => {
      const grid = document.createElement('div');
      grid.className = 'cpagrip-offer-grid';
      offers.forEach((offer) => {
        const card = document.createElement('article');
        card.className = 'cpagrip-offer-card';
        if (typeof offer.category === 'string' && offer.category.trim()) {
          const category = document.createElement('span');
          category.className = 'cpagrip-offer-category';
          category.textContent = offer.category.trim();
          card.appendChild(category);
        }
        const title = document.createElement('h3');
        title.textContent = typeof offer.title === 'string' && offer.title.trim() ? offer.title.trim() : text.action;
        card.appendChild(title);
        if (typeof offer.description === 'string' && offer.description.trim()) {
          const description = document.createElement('p');
          description.textContent = offer.description.trim();
          card.appendChild(description);
        }
        const note = document.createElement('p');
        note.className = 'cpagrip-offer-note';
        note.textContent = text.note;
        card.appendChild(note);
        const link = document.createElement('a');
        link.className = 'cpagrip-offer-action';
        link.href = safeOfferUrl(offer.offerlink);
        link.target = '_blank';
        link.rel = 'sponsored nofollow noopener noreferrer';
        link.textContent = text.action;
        card.appendChild(link);
        grid.appendChild(card);
      });
      slot.replaceChildren(grid);
    });
    return true;
  }

  function finish(payload, failed = false) {
    if (resolved) return;
    resolved = true;
    window.clearTimeout(timer);
    if (failed) showMessage(text.error);
    else offersRendered = renderOffers(payload);
    maybeStartPolling();
    if (script) script.remove();
    try { delete window[callbackName]; } catch { window[callbackName] = undefined; }
  }

  function loadOffers() {
    if (requested) return;
    requested = true;
    showMessage(text.loading);
    try {
      currentTrackingId = createTrackingId();
    } catch {
      showMessage(text.error);
      return;
    }

    const registration = registerTrackingId(currentTrackingId);
    registration.then((registered) => {
      registrationSucceeded = registered;
      maybeStartPolling();
    });

    window[callbackName] = (payload) => finish(payload);
    const feed = new URL('https://www.cpagrip.com/common/offer_feed_json.php');
    feed.searchParams.set('user_id', '2568755');
    feed.searchParams.set('pubkey', 'de3ee28d2973bb7822cd4bdd93acfa1e');
    feed.searchParams.set('callback', callbackName);
    feed.searchParams.set('tracking_id', currentTrackingId);
    script = document.createElement('script');
    script.async = true;
    script.referrerPolicy = 'strict-origin-when-cross-origin';
    script.src = feed.toString();
    script.onerror = () => finish(null, true);
    document.head.appendChild(script);
    timer = window.setTimeout(() => finish(null, true), 15000);
  }

  slots.forEach((slot) => {
    const button = slot.querySelector('[data-cpagrip-load]');
    const privacyNote = slot.querySelector('[data-cpagrip-privacy]');
    if (button) {
      button.textContent = text.load;
      button.addEventListener('click', loadOffers, { once: true });
    }
    if (privacyNote) privacyNote.textContent = text.privacy;
  });
})();
