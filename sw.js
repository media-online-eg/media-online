/* ميديا أون لاين — Service Worker
   السياسة:
   - صفحات الموقع: الشبكة أولًا، ثم النسخة المحفوظة عند انقطاع الاتصال.
   - الملفات الثابتة (صور/خطوط/أنماط/سكربتات): النسخة المحفوظة مع تحديث في الخلفية.
   - لوحة التحكم (admin): الشبكة فقط، بلا أي كاش، حتى لا تظهر نسخة قديمة.
*/
const CACHE = 'mo-site-v1';
const PRECACHE = [
  '/media-online/',
  '/media-online/index.html',
  '/media-online/404.html',
  '/media-online/manifest.json',
  '/media-online/icons/icon-192.png',
  '/media-online/icons/icon-512.png'
];

self.addEventListener('install', function (e) {
  self.skipWaiting();
  e.waitUntil(caches.open(CACHE).then(function (c) { return c.addAll(PRECACHE); }).catch(function () {}));
});

self.addEventListener('activate', function (e) {
  e.waitUntil(
    caches.keys()
      .then(function (keys) {
        return Promise.all(keys.filter(function (k) { return k !== CACHE; }).map(function (k) { return caches.delete(k); }));
      })
      .then(function () { return self.clients.claim(); })
  );
});

function isAdmin(url) {
  return /\/admin(\.html)?$/.test(url.pathname) || url.pathname.indexOf('/admin') !== -1;
}

self.addEventListener('fetch', function (e) {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  if (isAdmin(url)) return;

  if (req.mode === 'navigate') {
    e.respondWith(
      fetch(req)
        .then(function (res) {
          const copy = res.clone();
          caches.open(CACHE).then(function (c) { c.put(req, copy); }).catch(function () {});
          return res;
        })
        .catch(function () {
          return caches.match(req).then(function (hit) { return hit || caches.match('/media-online/index.html'); });
        })
    );
    return;
  }

  e.respondWith(
    caches.match(req).then(function (hit) {
      const net = fetch(req)
        .then(function (res) {
          const copy = res.clone();
          caches.open(CACHE).then(function (c) { c.put(req, copy); }).catch(function () {});
          return res;
        })
        .catch(function () { return hit; });
      return hit || net;
    })
  );
});
