// หน้าเว็บและโค้ด: ใช้ของใหม่จากเน็ตก่อน ถ้าออฟไลน์ใช้ที่เก็บไว้ ส่วนไฟล์เกมก้อนใหญ่ (.bin) หน้า play.html เก็บเอง
const SHELL = 'akp-shell-051d25dc5a', DATA = 'akp-data', FILES = ["cover.webp", "icon-180.png", "icon-192.png", "icon-512.png", "index.audio.position.worklet.js", "index.audio.worklet.js", "index.html", "index.js", "kanit-400.woff2", "kanit-600.woff2", "logo.webp", "manifest.webmanifest", "play.html"], BINS = ["engine-a1de379f734b.bin", "engine-6f7023af867e.bin", "game-2ccdd322a33b.bin", "game-5f423517bbc3.bin", "game-5f275ce4bbd7.bin"];
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(SHELL).then(c => c.addAll(FILES.map(f => new Request(f, { cache: 'reload' }))))); });
self.addEventListener('activate', e => e.waitUntil((async () => {
  for (const k of await caches.keys()) if (k.startsWith('akp-shell-') && k !== SHELL) await caches.delete(k);
  const box = await caches.open(DATA);
  for (const r of await box.keys()) if (!BINS.includes(r.url.split('/').pop())) await box.delete(r);
  await self.clients.claim();
})()));
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin || u.pathname.endsWith('.bin')) return;
  e.respondWith((async () => {
    try { const r = await fetch(e.request); if (r.ok) { return r; } throw r; }
    catch (x) {
      const box = await caches.open(SHELL);
      const hit = await box.match(e.request, { ignoreSearch: true }) || (e.request.mode === 'navigate' ? await box.match('index.html') : null);
      return hit || (x instanceof Response ? x : Response.error());
    }
  })());
});
