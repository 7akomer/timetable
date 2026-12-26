const V="tt-g1-v10";
const FILES=["./","index.html","manifest.webmanifest","replacements.json","icon-192.png","icon-512.png","apple-touch-icon.png"];
self.addEventListener("install",e=>{e.waitUntil(caches.open(V).then(c=>c.addAll(FILES)));self.skipWaiting()});
self.addEventListener("activate",e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==V).map(x=>caches.delete(x)))));self.clients.claim()});
self.addEventListener("fetch",e=>{
  if(e.request.method!=="GET")return;
  e.respondWith(fetch(e.request).then(r=>{const c=r.clone();caches.open(V).then(x=>x.put(e.request,c));return r}).catch(()=>caches.match(e.request,{ignoreSearch:true})));
});
self.addEventListener("notificationclick",e=>{
  e.notification.close();
  e.waitUntil(clients.matchAll({type:"window"}).then(l=>l.length?l[0].focus():clients.openWindow("./")));
});
self.addEventListener("push",e=>{
  e.waitUntil((async()=>{
    let n={};
    try{
      const cfg=await (await fetch("config.json",{cache:"no-store"})).json();
      const sub=await self.registration.pushManager.getSubscription();
      n=await (await fetch(cfg.pushApi+"/notice",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({endpoint:sub.endpoint})})).json();
    }catch(_){}
    await self.registration.showNotification(n.title||"حصة قريبة",{body:n.body||"افتح الجدول للتفاصيل",icon:"icon-192.png",badge:"icon-192.png",dir:"rtl",lang:"ar",tag:n.tag||"class"});
  })());
});
