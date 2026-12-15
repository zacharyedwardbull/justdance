// Offline support for the song finder.
// The main page holds every song, so saving it (plus icons and fonts) is enough
// for the finder and party planner to work with no signal. About 60 KB.
//
// The main page is network-first: when online you always get the latest list,
// and the saved copy is only used when the network is down or very slow.
// To switch offline support off for everyone, replace this file with one that
// calls self.registration.unregister() and deletes the caches.
const CACHE = 'jdf-v1';
const CORE = ['./', 'site.webmanifest', 'favicon.svg', 'favicon.ico', 'icon-192.png', 'apple-touch-icon.png'];
const FONTS = /^https:\/\/fonts\.(googleapis|gstatic)\.com\//;
const TIMEOUT = 3500;   // ms to wait for the network before using the saved copy

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(CORE)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

const home = new URL('./', self.registration.scope).href;
const isHome = url => url.origin === self.location.origin &&
  (url.href.split(/[?#]/)[0] === home || url.href.split(/[?#]/)[0] === home + 'index.html');

function offlinePage() {
  return new Response(`<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>You're offline</title>
<style>body{font:17px/1.5 system-ui,sans-serif;margin:0;padding:40px 20px;background:#e5007d;color:#fff;text-align:center}
a{display:inline-block;margin-top:16px;padding:12px 20px;border-radius:999px;background:#ffd23f;color:#1d0b2a;font-weight:800;text-decoration:none}</style></head>
<body><h1>You're offline</h1><p>This page isn't saved on your phone, but the song finder and party planner still work.</p>
<a href="${home}">Open the song finder</a></body></html>`, {headers: {'Content-Type': 'text/html; charset=utf-8'}});
}

async function networkFirst(req) {
  const cache = await caches.open(CACHE);
  const net = fetch(req).then(res => {
    if (res.ok) cache.put(home, res.clone());
    return res;
  });
  net.catch(() => {});                // a late failure after the saved copy was used is fine
  const slow = new Promise(r => setTimeout(r, TIMEOUT)).then(() => cache.match(home));
  try {
    return await Promise.race([net, slow.then(r => r || net)]);
  } catch (_) {
    return (await cache.match(home)) || offlinePage();
  }
}

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (isHome(url)) { e.respondWith(networkFirst(req)); return; }
  if (FONTS.test(req.url)) {          // fonts never change: saved copy first
    e.respondWith(caches.open(CACHE).then(c => c.match(req).then(hit => hit || fetch(req).then(res => {
      if (res.ok || res.type === 'opaque') c.put(req, res.clone());
      return res;
    }))));
    return;
  }
  if (url.origin !== self.location.origin) return;
  if (req.mode === 'navigate') {      // other pages: normal when online, a friendly note when offline
    e.respondWith(fetch(req).catch(() => offlinePage()));
    return;
  }
  if (CORE.some(p => url.href === new URL(p, self.registration.scope).href)) {
    e.respondWith(caches.match(req).then(hit => hit || fetch(req)));
  }
});
