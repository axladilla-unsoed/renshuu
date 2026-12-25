/* ============ penyimpanan per item + gabung (sinkron antar perangkat) ============ */
// Satu state di localStorage 'renshuuState':
//   {schema:1, resetAt:<ms>, items:{<key>:{updatedAt:<ms>, data:{...}}}}
// key: 'read:<kana>' (kanaTrainerProgress.items), 'write:<kana>' (kanaWriteProgress.items),
//      'word:<id>' (kanaWriteProgress.words, menulis kata level 5), 'vocab:<id>' (vocabTrainerProgress.items),
//      'settings' (objek settings utuh), 'kanji:<id>' disiapkan untuk fase 2.
// Aturan gabung (sama dengan server/sync_server.py): resetAt = max; per key updatedAt terbesar menang
// (seri: sisi pertama); lalu buang item dengan updatedAt < resetAt.
const KEYS={read:'kanaTrainerProgress',write:'kanaWriteProgress',vocab:'vocabTrainerProgress',settings:'settings',kanji:'kanjiTrainerProgress'};
const VERSION=1, SCHEMA=1, STATE_KEY='renshuuState', SYNC_META_KEY='renshuuSyncMeta';
// track in-memori -> prefix key
const TRACKS=[['read','read',()=>DB.read.items],['write','write',()=>DB.write.items],['wword','word',()=>DB.write.words],['vocab','vocab',()=>DB.vocab.items]];
const SET_DEF={version:VERSION,tol:1,kanaSet:{script:'hiragana',groups:['dasar']},quizDir:'type',
  vocab:{cat:'greeting',due:true,dir:'prod',form:'sopan'}};
const DB={read:{version:VERSION,items:{}},write:{version:VERSION,items:{},words:{}},vocab:{version:VERSION,items:{}}};
const settings=structuredClone(SET_DEF);
let ST={schema:SCHEMA,resetAt:0,items:{}};
let STATE_NOTE=''; // catatan migrasi untuk halaman Tentang

const isNum=v=>typeof v==='number'&&isFinite(v)&&v>=0;
function validState(o){
  if(!o||typeof o!=='object'||Array.isArray(o)) throw new Error('bukan objek JSON');
  if(o.schema!==SCHEMA) throw new Error('schema bukan '+SCHEMA);
  const r=o.resetAt??0; if(!isNum(r)) throw new Error('resetAt tidak valid');
  if(!o.items||typeof o.items!=='object'||Array.isArray(o.items)) throw new Error('items tidak valid');
  const items={};
  for(const [k,it] of Object.entries(o.items)){
    if(!k||k.length>200||!it||typeof it!=='object'||!isNum(it.updatedAt)||!('data' in it)) throw new Error('item '+k.slice(0,40)+' tidak valid');
    items[k]={updatedAt:it.updatedAt,data:it.data};
  }
  return {schema:SCHEMA,resetAt:r,items};
}
function mergeStates(a,b){
  const resetAt=Math.max(a.resetAt||0,b.resetAt||0), items=Object.assign({},a.items);
  for(const [k,it] of Object.entries(b.items)){ const cur=items[k]; if(!cur||it.updatedAt>cur.updatedAt) items[k]=it; }
  for(const k of Object.keys(items)) if(items[k].updatedAt<resetAt) delete items[k];
  return {schema:SCHEMA,resetAt,items};
}

const Store={
  raw(key){ try{ return JSON.parse(localStorage.getItem(key)); }catch(e){ return null; } },
  put(key,obj){ try{ localStorage.setItem(key,JSON.stringify(obj)); return true; }catch(e){ return false; } },
  writeState(){ Store.put(STATE_KEY,ST); },
};

// state lama versi 1 (empat key terpisah) -> state per item, dicap waktu migrasi supaya ikut terunggah
function migrateV1(now){
  // catatan kosong (dibuat saat item hanya ditampilkan) tidak membawa informasi, dilewati
  const items={}, put=(k,d)=>{ if(k==='settings'||!blankRec(d)) items[k]={updatedAt:now,data:d}; };
  let n=0;
  const r=Store.raw(KEYS.read), w=Store.raw(KEYS.write), v=Store.raw(KEYS.vocab), s=Store.raw(KEYS.settings);
  if(r&&r.version===VERSION&&r.items) for(const [id,d] of Object.entries(r.items)){ put('read:'+id,d); n++; }
  if(w&&w.version===VERSION){ for(const [id,d] of Object.entries(w.items||{})){ put('write:'+id,d); n++; }
    for(const [id,d] of Object.entries(w.words||{})){ put('word:'+id,d); n++; } }
  if(v&&v.version===VERSION&&v.items) for(const [id,d] of Object.entries(v.items)){ put('vocab:'+id,d); n++; }
  if(s&&s.version===VERSION){ put('settings',Object.assign(structuredClone(SET_DEF),s)); }
  n=Object.keys(items).filter(k=>k!=='settings').length;
  if(n||items.settings) STATE_NOTE=`Data versi 1 dipindahkan ke format baru: ${n} catatan progress${items.settings?' dan setelan':''}`;
  return {schema:SCHEMA,resetAt:0,items};
}

// state -> objek in-memori (DB, settings). Objek diganti isinya, referensi tetap.
function hydrate(){
  const fresh={read:{},write:{},wword:{},vocab:{}}, pre=Object.fromEntries(TRACKS.map(([t,p])=>[p+':',t]));
  for(const [k,it] of Object.entries(ST.items)){
    const i=k.indexOf(':'); if(i<0) continue; const t=pre[k.slice(0,i+1)];
    if(t&&it.data&&typeof it.data==='object') fresh[t][k.slice(i+1)]=structuredClone(it.data);
  }
  DB.read.items=fresh.read; DB.write.items=fresh.write; DB.write.words=fresh.wword; DB.vocab.items=fresh.vocab;
  const s=ST.items.settings&&ST.items.settings.data;
  for(const k of Object.keys(settings)) delete settings[k];
  Object.assign(settings,structuredClone(SET_DEF),s&&typeof s==='object'?structuredClone(s):{});
}

// objek in-memori -> state: hanya item yang berubah dicap updatedAt=sekarang
// Catatan kosong (belum pernah dijawab) dan setelan bawaan yang belum pernah diubah tidak dicap,
// supaya perangkat baru tidak menimpa progress/setelan perangkat lain dengan nilai kosong.
const SET_DEF_JSON=JSON.stringify(SET_DEF);
function blankRec(d){ return !d||(typeof d==='object'&&!(d.right>0)&&!(d.wrong>0)&&!(d.hist&&d.hist.length)&&!(d.guideLevel>1)&&!(d.clean>0)&&!(d.fail>0)); }
function persist(){
  const now=Date.now(); let changed=0;
  const stamp=(key,data)=>{ const cur=ST.items[key]; const j=JSON.stringify(data);
    if(!cur&&(key==='settings'?j===SET_DEF_JSON:blankRec(data))) return;
    if(!cur||JSON.stringify(cur.data)!==j){ ST.items[key]={updatedAt:Math.max(now,ST.resetAt,cur?cur.updatedAt+1:0),data:JSON.parse(j)}; changed++; } };
  TRACKS.forEach(([,p,get])=>{ for(const [id,d] of Object.entries(get())) stamp(p+':'+id,d); });
  stamp('settings',settings);
  if(changed) Store.writeState();
  return changed;
}

function loadState(){
  const raw=Store.raw(STATE_KEY); let ok=false;
  if(raw){ try{ ST=validState(raw); ok=true; }catch(e){} }
  if(!ok){ ST=migrateV1(Date.now()); Store.writeState(); }
  hydrate();
}
// gabung state lain ke lokal; true bila data lokal berubah
function absorbState(other,{remoteFirst=false}={}){
  const before=JSON.stringify(ST);
  ST=remoteFirst?mergeStates(other,ST):mergeStates(ST,other);
  const changed=JSON.stringify(ST)!==before;
  if(changed){ Store.writeState(); hydrate(); }
  return changed;
}
// reset: semua progress dihapus, resetAt=sekarang supaya menyebar ke perangkat lain. Setelan dipertahankan.
function resetProgress(){
  const now=Date.now();
  ST={schema:SCHEMA,resetAt:now,items:{settings:{updatedAt:now,data:structuredClone(settings)}}};
  Store.writeState(); hydrate();
  [KEYS.read,KEYS.write,KEYS.vocab].forEach(k=>{ try{ localStorage.removeItem(k); }catch(e){} });
}

loadState();
const saveSettings=()=>persist();
