self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
async function link(gid) {
  const r = await (await caches.open('koode')).match('/t/' + gid);
  return r ? '/#' + await r.text() : '/';
}
self.addEventListener('push', e => {
  let d = {}; try { d = e.data.json(); } catch (_) {}
  const calm = d.type === 'safe' || d.type === 'walk' || d.type === 'back';
  e.waitUntil(self.registration.showNotification(d.title || 'Koode', {
    body: d.body || '', tag: 'koode-' + (d.gid || ''), renotify: true, requireInteraction: !calm,
    icon: '/icon-192.png', badge: '/badge.png', data: { gid: d.gid },
    vibrate: calm ? [200] : [600, 150, 600, 150, 600, 150, 1200]
  }));
});
self.addEventListener('notificationclick', e => {
  e.notification.close();
  e.waitUntil((async () => {
    const u = await link(e.notification.data && e.notification.data.gid);
    for (const c of await self.clients.matchAll({ type: 'window', includeUncontrolled: true })) {
      if (new URL(c.url).hash === u.slice(1)) return c.focus();
    }
    return self.clients.openWindow(u);
  })());
});
