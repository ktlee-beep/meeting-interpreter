const CACHE = 'meeting-mobile-v2';
const FILES = ['./mobile.html', './mobile-manifest.json'];

self.addEventListener('install', e => {
    e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)));
    self.skipWaiting();
});

self.addEventListener('activate', e => {
    // 자신의 구버전 캐시만 삭제 (다른 SW 캐시는 건드리지 않음)
    e.waitUntil(
        caches.keys().then(keys =>
            Promise.all(
                keys
                    .filter(k => k.startsWith('meeting-mobile-') && k !== CACHE)
                    .map(k => caches.delete(k))
            )
        )
    );
});

self.addEventListener('fetch', e => {
    // 페이지 탐색 요청은 가로채지 않음 (chrome-error:// 교차 출처 오류 방지)
    if (e.request.mode === 'navigate') return;
    // 번역 API는 캐시 안 함
    if (e.request.url.includes('translate') || e.request.url.includes('mymemory')) return;
    e.respondWith(
        fetch(e.request)
            .then(res => {
                const clone = res.clone();
                caches.open(CACHE).then(c => c.put(e.request, clone));
                return res;
            })
            .catch(() => caches.match(e.request))
    );
});
