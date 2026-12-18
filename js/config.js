/* Weaver public config — safe placeholders only. NEVER put real API keys here:
   this file is served to every visitor. The dream interpreter works fully
   client-side (js/dream-engine.js) with no key at all.
   Optional: point backendUrl at your own server (e.g. a Render/FastAPI app
   exposing POST /api/interpret {dream, language}) and set useBackend:true.
   If the backend is unreachable the page falls back to the local engine. */
window.WEAVER_CONFIG = {
  backendUrl: "",            // e.g. "https://your-backend.example.com"
  useBackend: false,         // true = try backend first, local fallback
  backendTimeoutMs: 6000,
  analyticsId: "",           // placeholder, e.g. "G-XXXXXXXXXX"
  supportWhatsApp: ""        // placeholder, digits only
};
