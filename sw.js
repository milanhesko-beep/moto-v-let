// Moto Výlet – service worker: offline aplikácia + uložené mapové dlaždice
const SHELL = 'mv-shell-v14';
const TILES = 'tiles-v1';          // stiahnuté na offline jazdu (bez limitu)
const AUTO = 'tiles-auto', AUTO_MAX = 4000; // automaticky pri prezeraní (najstaršie sa mažú)
let putN = 0;
async function trim(){const c=await caches.open(AUTO);const k=await c.keys();if(k.length>AUTO_MAX)await Promise.all(k.slice(0,k.length-AUTO_MAX).map(r=>c.delete(r)))}
const SHELL_FILES = ['./', './index.html', './manifest.webmanifest', './icon-192.png', './icon-512.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(SHELL).then(c => c.addAll(SHELL_FILES)));
  self.skipWaiting();
});
self.addEventListener('activate', e => e.waitUntil(
  caches.keys().then(k => Promise.all(k.filter(n => n.startsWith('mv-shell-') && n !== SHELL).map(n => caches.delete(n)))).then(() => self.clients.claim())
));

const isTile = u => /basemaps\.cartocdn\.com|tile\.opentopomap\.org|arcgisonline\.com\/ArcGIS\/rest\/services\/World_(Imagery|Street_Map|Topo_Map)/.test(u);
const norm = u => u.replace(/:\/\/[a-d]\.basemaps\.cartocdn\.com/, '://a.basemaps.cartocdn.com')
                   .replace(/:\/\/[a-c]\.tile\.opentopomap\.org/, '://a.tile.opentopomap.org');

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = req.url;

  // Mapové dlaždice: najprv z pamäte, inak zo siete (a uložiť)
  if (isTile(url)) {
    e.respondWith((async () => {
      const key = norm(url);
      const hit = (await (await caches.open(TILES)).match(key)) || (await (await caches.open(AUTO)).match(key));
      if (hit) return hit;
      try {
        const r = await fetch(req);
        if (r.ok && r.type !== 'opaque') { const cp = r.clone(); caches.open(AUTO).then(c => c.put(key, cp)).then(() => { if (++putN % 100 === 0) trim(); }); }
        return r;
      } catch (err) {
        return new Response('', { status: 504 });
      }
    })());
    return;
  }

  // Samotná aplikácia: najprv sieť (aktualizácie), bez signálu uložená verzia
  if (new URL(url).origin === self.location.origin) {
    e.respondWith(
      fetch(req).then(r => {
        const copy = r.clone();
        caches.open(SHELL).then(c => c.put(req, copy));
        return r;
      }).catch(() => caches.match(req, { ignoreSearch: true }).then(r => r || caches.match('./index.html')))
    );
  }
});
