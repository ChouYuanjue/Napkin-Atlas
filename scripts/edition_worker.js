/* Generated into site/sw.js and the immutable release-specific root worker. */
/*__NAPKIN_RELEASE_CONFIG__*/
const SHELL='napkin-release-shell-'+BUILD.release;
const RUNTIME='napkin-release-runtime-'+BUILD.release;
const OFFLINE='napkin-offline-text-v1';
const ASSETS=new Set(BUILD.assets);
const pathFor=n=>BUILD.prefix+n;
const editionPath=/^\/edition-release\/[0-9a-f]{24}\//;
const canonical=u=>{
 const key=new URL(u,location.origin);
 // The namespace is content-addressed. Only its redundant query variants are
 // equivalent; never interpret an unversioned URL as a versioned resource.
 if(editionPath.test(key.pathname))key.search='';
 return key.href;
};
const requestFresh=url=>new Request(url,{cache:'reload'});
async function save(cache,url){
 const r=await fetch(requestFresh(new URL(url,location.origin)));
 if(!r.ok||r.type!=='basic')throw Error('Could not cache '+url);
 await cache.put(canonical(url),r);
}
async function inBatches(values,fn){
 const items=[...values];let next=0;
 await Promise.all(Array.from({length:Math.min(8,items.length)},async()=>{while(next<items.length)await fn(items[next++])}));
}
async function migratePrior(){
 // Never delete localStorage, IndexedDB or the user's offline text cache.
 // Refresh versioned counterparts of resources actually saved by the user,
 // using their new immutable URL, not a byte copy from an unverified old cache.
 const names=await caches.keys(), saved=new Set(), visited=new Set();
 for(const name of names){
  if(name===SHELL||name===RUNTIME||!(name===OFFLINE||name.startsWith('napkin-shell-')||name.startsWith('napkin-edition-read-')||name.startsWith('napkin-release-')))continue;
  const c=await caches.open(name);
  for(const req of await c.keys()){
   const u=new URL(req.url);if(u.origin!==location.origin)continue;
   const relative=u.pathname.startsWith('/edition/')?u.pathname.slice('/edition/'.length):editionPath.test(u.pathname)?u.pathname.replace(editionPath,''):null;
   if(relative&&ASSETS.has(relative)){if(name===OFFLINE)saved.add(relative);else visited.add(relative)}
  }
 }
 const runtime=await caches.open(RUNTIME), offline=await caches.open(OFFLINE), core=await caches.open(SHELL);
 await inBatches(visited,async n=>{const p=pathFor(n);if(!await core.match(p)&&!await runtime.match(p))await save(runtime,p).catch(()=>{})});
 await inBatches(saved,async n=>{const p=pathFor(n);if(await offline.match(p))return;const r=await core.match(p)||await runtime.match(p);if(r)await offline.put(p,r);else await save(offline,p).catch(()=>{})});
}
self.addEventListener('install',e=>e.waitUntil((async()=>{
 const c=await caches.open(SHELL);
 // Explicit reload bypasses cached HTTP validators/freshness; a distinct path
 // also prevents an old SW or CDN from supplying bytes from a previous graph.
 await inBatches(['/index.html','/catalog.json',...BUILD.core.map(pathFor)],p=>save(c,p));
 await migratePrior();
 await self.skipWaiting();
})()));
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));
const isRoute=p=>p==='/'||/^\/(?:read\/|labs(?:\/|$)|problems\/?$|glossary\/?$|about\/?$|review\/?$|sources\/?$|canvas\/?$|panorama\/?$)/.test(p);
const isLegacyExecutable=p=>p.startsWith('/edition/')&&/\.(?:m?js|css)$/.test(p);
async function findExact(key){
 // Exact immutable namespace only, including when another tab was left open
 // on a previous release. No ignoreSearch or arbitrary unversioned fallback.
 return await caches.match(key);
}
self.addEventListener('fetch',e=>{
 const u=new URL(e.request.url);
 if(e.request.method!=='GET'||u.origin!==location.origin||u.pathname.startsWith('/downloads/')||e.request.headers.has('Range'))return;
 e.respondWith((async()=>{
  const runtime=await caches.open(RUNTIME), shell=await caches.open(SHELL), offline=await caches.open(OFFLINE);
  if(editionPath.test(u.pathname)){
   const key=canonical(u);
   const hit=await shell.match(key)||await runtime.match(key)||await offline.match(key)||await findExact(key);
   if(hit)return hit;
   try{
    const r=await fetch(new Request(e.request,{cache:'reload'}));
    if(r.ok&&r.type==='basic'&&!e.request.headers.has('X-Napkin-Text-Cache'))await runtime.put(key,r.clone());
    return r;
   }catch{return Response.error()}
  }
  try{
   // Stable entrypoints, catalog, and legacy URLs must revalidate even behind
   // a CDN that injects its own max-age. JS for a current page is never here.
   const r=await fetch(new Request(e.request,{cache:'reload'}));
   if(r.ok&&r.type==='basic'&&!u.pathname.endsWith('.pdf')&&!e.request.headers.has('X-Napkin-Text-Cache'))await runtime.put(e.request,r.clone());
   return r;
  }catch{
   if(e.request.mode==='navigate'&&isRoute(u.pathname))return await shell.match('/index.html')||Response.error();
   if(isLegacyExecutable(u.pathname))return Response.error();
   return await runtime.match(e.request)||await shell.match(e.request)||await offline.match(e.request)||await caches.match(e.request)||Response.error();
  }
 })());
});
