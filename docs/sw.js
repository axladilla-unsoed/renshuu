/* Renshū service worker. Versi diisi saat build (hash isi dist). */
const VERSION='d4717d47f961';
const SHELL_CACHE='renshuu-shell-'+VERSION;
const FONT_CACHE='renshuu-fonts-v1';
const SHELL=["./index.html", "./manifest.webmanifest", "./icons/apple-touch-icon-180.png", "./icons/favicon-32.png", "./icons/icon-192.png", "./icons/icon-512.png", "./icons/icon-maskable-512.png"];
const FONT_HOSTS=['fonts.googleapis.com','fonts.gstatic.com'];

self.addEventListener('install',e=>{
  e.waitUntil(caches.open(SHELL_CACHE).then(c=>c.addAll(SHELL.map(u=>new Request(u,{cache:'reload'})))));
});
self.addEventListener('message',e=>{ if(e.data&&e.data.type==='skipWaiting') self.skipWaiting(); });
self.addEventListener('activate',e=>{
  e.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k!==SHELL_CACHE&&k!==FONT_CACHE).map(k=>caches.delete(k))))
    .then(()=>self.clients.claim()));
});

const scopePath=new URL(self.registration.scope).pathname;
function isApi(url){ return url.origin===self.location.origin&&url.pathname.startsWith(scopePath+'api/'); }
function isIndex(url,req){
  return req.mode==='navigate'||url.pathname===scopePath||url.pathname===scopePath+'index.html';
}

// index.html: stale-while-revalidate, pembaruan terpakai pada pembukaan berikutnya
async function indexSWR(e){
  const cache=await caches.open(SHELL_CACHE);
  const cached=await cache.match('./index.html');
  const net=fetch(e.request.mode==='navigate'?'./index.html':e.request,{cache:'no-cache'}).then(res=>{
    if(res&&res.ok&&res.type==='basic') cache.put('./index.html',res.clone());
    return res;
  }).catch(()=>null);
  if(cached){ e.waitUntil(net); return cached; }
  return (await net)||new Response('Offline',{status:503,headers:{'Content-Type':'text/plain; charset=utf-8'}});
}
// font Google: cache-first, disimpan saat pertama dimuat
async function fontCacheFirst(req){
  const cache=await caches.open(FONT_CACHE);
  const hit=await cache.match(req);
  if(hit) return hit;
  const res=await fetch(req);
  if(res&&(res.ok||res.type==='opaque')) cache.put(req,res.clone());
  return res;
}
async function shellCacheFirst(req){
  const hit=await caches.match(req,{ignoreSearch:true});
  return hit||fetch(req);
}

self.addEventListener('fetch',e=>{
  const req=e.request;
  if(req.method!=='GET') return;
  const url=new URL(req.url);
  if(isApi(url)) return; // /api/* tidak pernah di-cache
  if(FONT_HOSTS.includes(url.hostname)){ e.respondWith(fontCacheFirst(req)); return; }
  if(url.origin!==self.location.origin) return;
  if(isIndex(url,req)){ e.respondWith(indexSWR(e)); return; }
  e.respondWith(shellCacheFirst(req));
});
