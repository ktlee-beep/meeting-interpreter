// Service Worker - 회의통역기 PWA
const CACHE_NAME = 'meeting-interpreter-v2';
const CACHE_FILES = [
  './interpreter.html',
  './manifest.json'
];

// 설치 시 캐시 저장
self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE_NAME).then(cache => {
      return cache.addAll(CACHE_FILES);
    })
  );
  self.skipWaiting();
});

// 활성화 시 자신의 구버전 캐시만 삭제
self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys().then(keys =>
      Promise.all(
        keys
          .filter(k => k.startsWith('meeting-interpreter-') && k !== CACHE_NAME)
          .map(k => caches.delete(k))
      )
    )
  );
});

// 네트워크 우선, 실패 시 캐시 사용
self.addEventListener('fetch', event => {
  // 페이지 탐색 요청은 서비스워커가 가로채지 않음
  // (서버 미실행 시 chrome-error:// 컨텍스트에서 교차 출처 오류 방지)
  if (event.request.mode === 'navigate') return;

  // 번역 API 요청은 캐시하지 않음
  if (event.request.url.includes('translate') || event.request.url.includes('mymemory')) {
    return; // 네트워크 직접 사용
  }

  event.respondWith(
    fetch(event.request)
      .then(res => {
        // 성공 시 캐시 업데이트
        const clone = res.clone();
        caches.open(CACHE_NAME).then(cache => cache.put(event.request, clone));
        return res;
      })
      .catch(() => caches.match(event.request))
  );
});
