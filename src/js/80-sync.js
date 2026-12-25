/* ============ sinkron antar perangkat + service worker ============ */
// POST seluruh state lokal ke ./api/sync, server menggabungkan dan mengembalikan state gabungan,
// lalu digabung lagi ke lokal dengan aturan yang sama. Gagal/offline/file:// = diam, aplikasi tetap jalan.
const Sync={
  busy:false, again:false, timer:null,
  meta(){ return Store.raw(SYNC_META_KEY)||{}; },
  setMeta(m){ Store.put(SYNC_META_KEY,Object.assign(Sync.meta(),m)); if(CUR==='about') aboutSyncStatus(); },
  local:()=>location.protocol==='file:',
  // Sinkron hanya tampil bila server sinkron ada di domain ini (cek ./api/health).
  // Ada = jawaban {ok:true} atau 401 (di balik basic auth). Tidak ada = 404/bukan JSON, misalnya GitHub Pages.
  // Gagal jaringan = belum tahu, pakai hasil terakhir yang tersimpan.
  probing:null,
  avail(){ return !Sync.local()&&Sync.meta().server===true; },
  show(){ document.body.classList.toggle('has-sync',Sync.avail()); },
  probe(){
    if(Sync.local()) return Promise.resolve(false);
    if(Sync.probing) return Sync.probing;
    Sync.probing=(async()=>{
      try{
        const res=await fetch('./api/health',{credentials:'same-origin',cache:'no-store'});
        let found=res.status===401;
        if(res.ok){ try{ found=(await res.json()).ok===true; }catch(e){ found=false; } }
        Store.put(SYNC_META_KEY,Object.assign(Sync.meta(),{server:found}));
      }catch(e){ Sync.probing=null; }
      Sync.show(); return Sync.avail();
    })();
    return Sync.probing;
  },
  soon(){ clearTimeout(Sync.timer); Sync.timer=setTimeout(()=>Sync.run(),800); },
  async run(){
    if(!(await Sync.probe())) return false;
    if(Sync.busy){ Sync.again=true; return false; }
    Sync.busy=true; let changed=false;
    try{
      persist();
      const ctl=new AbortController(), to=setTimeout(()=>ctl.abort(),15000);
      let res;
      try{ res=await fetch('./api/sync',{method:'POST',credentials:'same-origin',cache:'no-store',signal:ctl.signal,
        headers:{'Content-Type':'application/json'},body:JSON.stringify(ST)}); }
      finally{ clearTimeout(to); }
      if(!res.ok) throw new Error(res.status===401?'perlu masuk ulang (401)':res.status===413?'data terlalu besar (413)':`server menjawab ${res.status}`);
      let remote; try{ remote=validState(await res.json()); }catch(e){ throw new Error('jawaban server tidak valid'); }
      changed=absorbState(remote,{remoteFirst:true});
      Sync.setMeta({last:Date.now(),error:''});
      if(changed) Sync.rerender();
    }catch(e){
      const why=e.name==='AbortError'?'waktu habis':(e instanceof TypeError?'tidak ada koneksi ke server':e.message);
      Sync.setMeta({error:why,errorAt:Date.now()});
    }finally{
      Sync.busy=false;
      if(Sync.again){ Sync.again=false; Sync.soon(); }
    }
    return changed;
  },
  // layar pasif digambar ulang; layar latihan tidak diganggu (data baru dipakai di kartu berikutnya)
  rerender(){ if(['home','stats','about'].includes(CUR)) SCREENS[CUR]({}); },
};
addEventListener('online',()=>Sync.soon());
document.addEventListener('visibilitychange',()=>{
  if(document.visibilityState==='visible'&&Date.now()-(Sync.meta().last||0)>120000) Sync.soon();
});

function fmtTime(ms){ return new Date(ms).toLocaleString('id-ID',{day:'numeric',month:'long',year:'numeric',hour:'2-digit',minute:'2-digit'}); }
function aboutSyncStatus(){
  const el=$('#aSync'); if(!el) return; const m=Sync.meta();
  let t;
  if(Sync.local()) t='Mode file lokal, sinkron tidak aktif';
  else if(m.error&&(m.errorAt||0)>=(m.last||0)) t=`Gagal sinkron: ${m.error}`+(m.last?`. Terakhir berhasil ${fmtTime(m.last)}`:'');
  else if(m.last) t=`Terakhir sinkron: ${fmtTime(m.last)}`;
  else t='Belum pernah sinkron';
  el.textContent=t;
  $('#aSyncNow').hidden=Sync.local();
}

/* ---------- service worker (hanya https atau localhost, tidak di file://) ---------- */
function registerSW(){
  const okHost=location.protocol==='https:'||['localhost','127.0.0.1'].includes(location.hostname);
  if(!('serviceWorker' in navigator)||!okHost||Sync.local()) return;
  // manifest dan ikon hanya dipasang saat disajikan lewat http(s)
  [['manifest','manifest.webmanifest'],['icon','icons/favicon-32.png'],['apple-touch-icon','icons/apple-touch-icon-180.png']].forEach(([rel,href])=>{
    const l=document.createElement('link'); l.rel=rel; l.href=href; document.head.appendChild(l); });
  navigator.serviceWorker.register('./sw.js').then(reg=>{
    const show=()=>{ const n=$('#swNote'); if(n&&reg.waiting&&navigator.serviceWorker.controller) n.hidden=false; };
    show();
    reg.addEventListener('updatefound',()=>{ const w=reg.installing; w&&w.addEventListener('statechange',()=>{ if(w.state==='installed') show(); }); });
    $('#swReload').onclick=()=>{ if(reg.waiting) reg.waiting.postMessage({type:'skipWaiting'}); else location.reload(); };
    let reloading=false;
    navigator.serviceWorker.addEventListener('controllerchange',()=>{ if(!reloading&&!$('#swNote').hidden){ reloading=true; location.reload(); } });
    setInterval(()=>reg.update().catch(()=>{}),3600e3);
  }).catch(()=>{});
}
