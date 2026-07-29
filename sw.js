/**
 * sw.js — 韓食苑 Hanshikwon PWA Service Worker
 * --------------------------------------------------------
 * 策略：
 *  1. App Shell（本站核心檔案）    -> Cache First，安裝時預先快取
 *  2. 導覽頁面 (HTML navigation)    -> Network First，失敗時回退到快取的 index.html
 *  3. 第三方 CDN 靜態資源 (Tailwind / Google Fonts / Phosphor Icons)
 *                                    -> Stale-While-Revalidate（先給快取，背景更新）
 *  4. 外部圖片 (Unsplash / placehold) -> Cache First + 逾時回退，減少重複下載流量
 */

const SW_VERSION = "v1.0.0";
const APP_SHELL_CACHE = `hanshikwon-shell-${SW_VERSION}`;
const RUNTIME_CACHE = `hanshikwon-runtime-${SW_VERSION}`;
const IMAGE_CACHE = `hanshikwon-images-${SW_VERSION}`;

const ALL_CACHES = [APP_SHELL_CACHE, RUNTIME_CACHE, IMAGE_CACHE];

// 需要在安裝階段就預先快取的本站核心檔案（App Shell）
const APP_SHELL_ASSETS = [
  "./",
  "./index.html",
  "./manifest.json",
  "./icons/icon-72x72.png",
  "./icons/icon-96x96.png",
  "./icons/icon-128x128.png",
  "./icons/icon-144x144.png",
  "./icons/icon-152x152.png",
  "./icons/icon-192x192.png",
  "./icons/icon-384x384.png",
  "./icons/icon-512x512.png",
  "./icons/icon-maskable-192x192.png",
  "./icons/icon-maskable-512x512.png",
  "./icons/apple-touch-icon.png",
  "./icons/favicon-32x32.png",
  "./icons/favicon-16x16.png",
];

// 需要用 Stale-While-Revalidate 快取的第三方主機（CSS / JS / 字型）
const RUNTIME_HOSTS = [
  "cdn.tailwindcss.com",
  "fonts.googleapis.com",
  "fonts.gstatic.com",
  "unpkg.com",
];

// 圖片主機（用 Cache First）
const IMAGE_HOSTS = ["images.unsplash.com", "placehold.co"];

/* -------------------------------------------------------------------- */
/* Install: 預先快取 App Shell                                          */
/* -------------------------------------------------------------------- */
self.addEventListener("install", (event) => {
  event.waitUntil(
    (async () => {
      const cache = await caches.open(APP_SHELL_CACHE);
      try {
        await cache.addAll(APP_SHELL_ASSETS);
      } catch (err) {
        // 個別檔案快取失敗不應阻擋整體安裝（例如離線開發環境下路徑不同）
        console.warn("[sw.js] App shell 部分資源快取失敗：", err);
      }
      self.skipWaiting();
    })()
  );
});

/* -------------------------------------------------------------------- */
/* Activate: 清除舊版快取                                                */
/* -------------------------------------------------------------------- */
self.addEventListener("activate", (event) => {
  event.waitUntil(
    (async () => {
      const keys = await caches.keys();
      await Promise.all(
        keys
          .filter((key) => !ALL_CACHES.includes(key))
          .map((key) => caches.delete(key))
      );
      await self.clients.claim();
    })()
  );
});

/* -------------------------------------------------------------------- */
/* Fetch: 依資源類型分派快取策略                                          */
/* -------------------------------------------------------------------- */
self.addEventListener("fetch", (event) => {
  const { request } = event;

  // 只處理 GET 請求，其餘（POST 等）直接放行
  if (request.method !== "GET") return;

  const url = new URL(request.url);

  // 1) HTML 導覽請求 -> Network First，離線時回退快取的 index.html
  if (request.mode === "navigate") {
    event.respondWith(networkFirstNavigation(request));
    return;
  }

  // 2) 第三方 CDN 資源（Tailwind / 字型 / Phosphor Icons）-> SWR
  if (RUNTIME_HOSTS.includes(url.hostname)) {
    event.respondWith(staleWhileRevalidate(request, RUNTIME_CACHE));
    return;
  }

  // 3) 外部圖片來源 -> Cache First
  if (IMAGE_HOSTS.includes(url.hostname)) {
    event.respondWith(cacheFirst(request, IMAGE_CACHE));
    return;
  }

  // 4) 本站同源靜態資源（icons、manifest 等）-> Cache First
  if (url.origin === self.location.origin) {
    event.respondWith(cacheFirst(request, APP_SHELL_CACHE));
    return;
  }

  // 其餘請求交給瀏覽器預設行為
});

/* -------------------------------------------------------------------- */
/* 快取策略實作                                                          */
/* -------------------------------------------------------------------- */

async function networkFirstNavigation(request) {
  const cache = await caches.open(APP_SHELL_CACHE);
  try {
    const networkResponse = await fetch(request);
    cache.put("./index.html", networkResponse.clone());
    return networkResponse;
  } catch (err) {
    const cached =
      (await cache.match(request)) || (await cache.match("./index.html"));
    if (cached) return cached;
    return new Response(
      "<h1>目前離線中</h1><p>請確認網路連線後再試一次。</p>",
      { headers: { "Content-Type": "text/html; charset=utf-8" }, status: 503 }
    );
  }
}

async function cacheFirst(request, cacheName) {
  const cache = await caches.open(cacheName);
  const cached = await cache.match(request);
  if (cached) return cached;

  try {
    const response = await fetch(request);
    if (response && response.status === 200) {
      cache.put(request, response.clone());
    }
    return response;
  } catch (err) {
    return cached || Response.error();
  }
}

async function staleWhileRevalidate(request, cacheName) {
  const cache = await caches.open(cacheName);
  const cached = await cache.match(request);

  const networkFetch = fetch(request)
    .then((response) => {
      if (response && response.status === 200) {
        cache.put(request, response.clone());
      }
      return response;
    })
    .catch(() => cached);

  return cached || networkFetch;
}

/* -------------------------------------------------------------------- */
/* 監聽前端傳來的訊息（例如：手動觸發跳過等待、清除快取）                    */
/* -------------------------------------------------------------------- */
self.addEventListener("message", (event) => {
  if (event.data === "SKIP_WAITING") {
    self.skipWaiting();
  }
  if (event.data === "CLEAR_CACHE") {
    event.waitUntil(
      caches.keys().then((keys) => Promise.all(keys.map((k) => caches.delete(k))))
    );
  }
});
