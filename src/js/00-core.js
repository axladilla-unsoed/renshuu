/* ============ inti: utilitas, data, penyimpanan, navigasi ============ */
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const NS='http://www.w3.org/2000/svg';
const esc=s=>String(s??'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
const shuffle=a=>a.map(v=>[Math.random(),v]).sort((x,y)=>x[0]-y[0]).map(x=>x[1]);
const jp=s=>`<span lang="ja">${esc(s)}</span>`;
function seg(id,fn){ $$(id+' button').forEach(b=>b.onclick=()=>{ $$(id+' button').forEach(x=>x.classList.toggle('on',x===b)); fn(b.dataset); }); }
function segSet(id,attr,val){ $$(id+' button').forEach(x=>x.classList.toggle('on',x.dataset[attr]===String(val))); }

/* ---------- data kana ---------- */
const KANA_BY=Object.fromEntries(KANA.map(k=>[k.char,k]));
const SMALL='ぁぃぅぇぉゃゅょっゎァィゥェォャュョッヮ';
const cellsOf=s=>[...s];
const ROM=ch=>KANA_BY[ch]?KANA_BY[ch].romaji:'';
const GROUP_LABEL={dasar:'Dasar',dakuten:'Dakuten',youon:'Youon',khusus:'Khusus'};
// pasangan kembar untuk pengecoh (wajib dari SPEC 2.1, ditambah beberapa yang jelas)
const TWINS=[['ぬ','め'],['れ','わ','ね'],['さ','ち'],['う','つ'],['ま','も'],['ニ','ミ'],['シ','ツ'],['ソ','ン'],['ク','ケ','タ'],['ウ','ワ','フ'],
  ['る','ろ'],['は','ほ'],['き','さ'],['い','り'],['ア','マ'],['コ','ユ'],['チ','テ'],['ノ','メ'],['ぬ','ね'],['シ','ミ']];
function twinsOf(ch){ const s=new Set(); TWINS.forEach(t=>{ if(t.includes(ch)) t.forEach(c=>c!==ch&&s.add(c)); }); return [...s]; }

/* ---------- data kosakata ---------- */
// kompatibilitas: kode lama membaca v.example (satu contoh); data baru punya v.examples (3-4 contoh)
VOCAB.forEach(v=>{ v.examples=v.examples||(v.example?[v.example]:[]); v.example=v.examples[0]||null; });
const VOCAB_BY=Object.fromEntries(VOCAB.map(v=>[v.id,v]));
const CATS={greeting:'Salam dan ungkapan',number:'Angka dan hitungan',time:'Waktu',people:'Orang',body:'Tubuh dan kesehatan',food:'Makanan dan minuman',
  place:'Tempat',verb:'Kata kerja',adjective:'Kata sifat',question:'Kata tanya',demonstrative:'Kata tunjuk',adverb:'Kata keterangan',other:'Benda dan lainnya'};
const catList=()=>Object.keys(CATS).filter(c=>VOCAB.some(v=>v.category===c));
function vocabCatSelect(id){ const cur=settings.vocab.cat;
  return `<select id="${id}" aria-label="Kategori">${catList().map(c=>`<option value="${c}" ${c===cur?'selected':''}>${CATS[c]} (${VOCAB.filter(v=>v.category===c).length})</option>`).join('')}<option value="all" ${cur==='all'?'selected':''}>Semua kategori (${VOCAB.length})</option></select>`; }

/* ---------- level kurikulum ---------- */
const LEVELS=[
  {n:1,t:'Hiragana dasar',s:'あいうえお',script:'hiragana',groups:['dasar']},
  {n:2,t:'Hiragana dakuten dan youon',s:'がぎゃっ',script:'hiragana',groups:['dakuten','youon','khusus']},
  {n:3,t:'Katakana dasar',s:'アイウエオ',script:'katakana',groups:['dasar']},
  {n:4,t:'Katakana dakuten, youon dan ー',s:'ガキャー',script:'katakana',groups:['dakuten','youon','khusus']},
  {n:5,t:'Kosakata N5',s:'たべます',vocab:true},
  {n:6,t:'Kanji N5',s:'日月山',soon:true},
];
const levelItems=(L,{quiz=false}={})=>KANA.filter(k=>k.script===L.script&&L.groups.includes(k.group)&&!(quiz&&k.group==='khusus'));

/* ---------- penyimpanan: lihat 01-store.js ---------- */

/* ---------- pemilih set kana (dipakai Kuis, Flashcard, Menulis) ---------- */
// filter kana per menu: 'kanaSet' (Kuis kana), 'flashSet' (Flashcard), 'writeSet' (Menulis).
// Menu yang belum punya filter sendiri memakai filter Kuis kana sampai filternya diubah.
const kset=key=>settings[key]||settings.kanaSet;
function setKset(key,v){ settings[key]=v; saveSettings(); }
function kanaSetItems({quiz=false,key='kanaSet'}={}){ const s=kset(key); return KANA.filter(k=>k.script===s.script&&s.groups.includes(k.group)&&!(quiz&&k.group==='khusus')); }
function kanaPicker(el,{khusus=false,key='kanaSet'}={},onChange){
  const s=structuredClone(kset(key)), gs=['dasar','dakuten','youon'].concat(khusus?['khusus']:[]);
  el.innerHTML=`<div class="seg" role="group" aria-label="Aksara">${['hiragana','katakana'].map(x=>`<button data-v="${x}" class="${s.script===x?'on':''}">${x==='hiragana'?'Hiragana':'Katakana'}</button>`).join('')}</div>
  <div class="seg" role="group" aria-label="Kelompok">${gs.map(g=>`<button data-g="${g}" aria-pressed="${s.groups.includes(g)}" class="${s.groups.includes(g)?'on':''}">${GROUP_LABEL[g]}</button>`).join('')}</div>`;
  el.querySelectorAll('[data-v]').forEach(b=>b.onclick=()=>{ s.script=b.dataset.v; setKset(key,s); kanaPicker(el,{khusus,key},onChange); onChange(); });
  el.querySelectorAll('[data-g]').forEach(b=>b.onclick=()=>{ const g=b.dataset.g, i=s.groups.indexOf(g);
    if(i>=0){ if(s.groups.filter(x=>gs.includes(x)).length<=1) return; s.groups.splice(i,1); } else s.groups.push(g);
    setKset(key,s); kanaPicker(el,{khusus,key},onChange); onChange(); });
}

/* ---------- normalisasi romaji (dipakai kedua sisi) ---------- */
function normR(s){ return String(s||'').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[\s\-'’.,?!~]/g,'')
  .replace(/sy/g,'sh').replace(/ty/g,'ch').replace(/zy|jy/g,'j').replace(/si/g,'shi').replace(/ti/g,'chi').replace(/tu/g,'tsu').replace(/(^|[^sc])hu/g,'$1fu').replace(/zi/g,'ji').replace(/du/g,'zu').replace(/di/g,'ji')
  .replace(/m(?=[bp])/g,'n').replace(/ou/g,'o').replace(/([aeiou])\1+/g,'$1'); }

/* ---------- navigasi ---------- */
const SCREENS={};
let CUR='home';
function go(id,opts){ if(!SCREENS[id]) id='home'; CUR=id;
  $$('.screen').forEach(s=>s.classList.toggle('active',s.id===id));
  $$('[data-go]').forEach(b=>b.classList.toggle('active',b.dataset.go===id));
  SCREENS[id](opts||{}); window.scrollTo(0,0); }
function initNav(){
  $$('[data-go]').forEach(b=>{ if(!SCREENS[b.dataset.go]) b.hidden=true; b.onclick=()=>go(b.dataset.go); });
  const n=$$('#botnav button').filter(b=>!b.hidden).length; $('#botnav').style.gridTemplateColumns=`repeat(${n},1fr)`;
}
