/* Service worker de TalentConnect (version 2).
   Règle : les PAGES et les FICHIERS du site ne sont jamais gardés en cache, pour qu'une mise en ligne
   soit toujours visible. Seule la page « hors connexion » et les icônes sont mémorisées.
   Les appels à l'API ne sont jamais mis en cache. */
const VERSION = "tc-v2";
const STATIC = `${VERSION}-static`;
const SHELL = ["/offline.html", "/favicon.svg", "/icons/icon-192.png", "/icons/icon-512.png"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(STATIC).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  // Supprime toutes les anciennes versions du cache (y compris « tc-v1 », qui gardait l'ancien accueil)
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => !k.startsWith(VERSION)).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;              // API et autres sites : réseau direct
  if (url.pathname.startsWith("/api/")) return;

  if (req.mode === "navigate") {
    // Pages : toujours depuis le réseau. Hors connexion, on affiche la page d'information.
    e.respondWith(fetch(req).catch(() => caches.match("/offline.html")));
    return;
  }
  // Icônes et petits fichiers de la coquille : réseau d'abord, copie gardée seulement si hors connexion
  if (SHELL.includes(url.pathname)) {
    e.respondWith(fetch(req).then((res) => {
      const copy = res.clone();
      caches.open(STATIC).then((c) => c.put(req, copy));
      return res;
    }).catch(() => caches.match(req)));
  }
  // Tout le reste (fichiers du site) : réseau direct, jamais mis en cache.
});
