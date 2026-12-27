/* Ramayana — The Divine Journey: Offline Service Worker (ramayana-v2) */
const CACHE_NAME = 'ramayana-v2';

const CORE_PRECACHE = [
  './',
  './index.html',
  './styles.css',
  './game.js',
  './manifest.json',
  './assets/loc/en.json',
  './assets/loc/hi_roman.json',
  './assets/loc/hi_devanagari.json',
  './assets/icons/icon_lotus.png',
  './assets/icons/icon_lotus_192.png',
  './assets/icons/icon_lotus_512.png',
  './assets/icons/icon_bow_arrow.png',
  './assets/icons/icon_diya_lamp.png',
  './assets/icons/icon_herb.png',
  './assets/icons/icon_kamandalu.png',
  './assets/icons/icon_quiver.png',
  './assets/icons/icon_scroll.png',
  './assets/icons/icon_shield.png',
  './assets/icons/icon_sword.png',
  './vendor/three/build/three.module.js',
  './vendor/three/examples/jsm/loaders/GLTFLoader.js',
  './vendor/three/examples/jsm/utils/BufferGeometryUtils.js',
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then(async (cache) => {
      await Promise.allSettled(
        CORE_PRECACHE.map(async (url) => {
          try {
            const res = await fetch(url, { cache: 'no-cache' });
            if (res.ok) {
              await cache.put(url, res);
            }
          } catch (_err) {
            // Skip unavailable resource silently so install never bricks offline replay
          }
        })
      );
    }).then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(
        keys
          .filter((key) => key.startsWith('ramayana-') && key !== CACHE_NAME)
          .map((key) => caches.delete(key))
      )
    ).then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;

  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  // GLB models: stale-while-revalidate / cache-first for fast offline replay
  if (url.pathname.endsWith('.glb')) {
    event.respondWith(
      caches.open(CACHE_NAME).then(async (cache) => {
        const cached = await cache.match(req);
        const networkPromise = fetch(req)
          .then((res) => {
            if (res.ok) cache.put(req, res.clone());
            return res;
          })
          .catch(() => cached);
        return cached || networkPromise;
      })
    );
    return;
  }

  // App shell & assets: cache-first with network fallback
  event.respondWith(
    caches.match(req).then((cached) => {
      if (cached) return cached;
      return fetch(req)
        .then((res) => {
          if (res.ok && res.type === 'basic') {
            const copy = res.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(req, copy));
          }
          return res;
        })
        .catch(() => caches.match('./index.html'));
    })
  );
});
