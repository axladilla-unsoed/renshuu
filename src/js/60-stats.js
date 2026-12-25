/* ============ Statistik ============ */
const S={mode:'read',script:'hiragana',sel:null};
const VOW=['a','i','u','e','o'];
function gojuonCells(items){
  // susun kana dasar per baris gojuon (ya, wa, n diberi celah)
  const rows=[], cur={};
  items.forEach(k=>{ const r=k.romaji, cons=r==='n'?'nn':r.length===1?'':r.slice(0,-1), v=r==='n'?'a':r.slice(-1);
    const key=cons==='sh'?'s':cons==='ch'||cons==='ts'?'t':cons==='f'?'h':cons; if(!cur[key]){cur[key]=Array(5).fill(null);rows.push(cur[key]);}
    const vi=r==='wo'?4:VOW.indexOf(v); cur[key][vi]=k; });
  return rows.flat();
}
function statCell(k){
  if(!k) return '<div class="k" aria-hidden="true"></div>';
  const m=k.group==='khusus'&&S.mode==='read'?0:mastery(S.mode,k.char);
  return `<button class="k m${m} ${k.char.length>1?'y':''} ${S.sel===k.char?'sel':''}" data-c="${k.char}" aria-label="${k.char} ${k.romaji}"><span lang="ja">${k.char}</span><small>${esc(k.romaji.replace('tsu kecil','tsu kcl').replace('pemanjang','panjang'))}</small></button>`;
}
function renderStats(){
  segSet('#sMode','m',S.mode); segSet('#sScript','s',S.script);
  const its=KANA.filter(k=>k.script===S.script), g=x=>its.filter(k=>k.group===x);
  const sec=(t,cls,cells)=>`<p class="ghead">${t}</p><div class="kgrid ${cls}">${cells.map(statCell).join('')}</div>`;
  $('#sGrid').innerHTML=sec('Dasar','',gojuonCells(g('dasar')))+sec('Dakuten dan handakuten','',g('dakuten'))+sec('Youon','c3',g('youon'))+sec(S.mode==='read'?'Khusus (hanya dilatih di Menulis)':'Khusus','c3',g('khusus'));
  $$('#sGrid button.k').forEach(b=>b.onclick=()=>{S.sel=b.dataset.c;renderStats();});
  const cnt=[0,0,0]; its.filter(k=>!(S.mode==='read'&&k.group==='khusus')).forEach(k=>cnt[mastery(S.mode,k.char)]++);
  $('#sSum').textContent=`${S.mode==='read'?'Membaca':'Menulis'} ${S.script}: ${cnt[2]} kokoh, ${cnt[1]} belajar, ${cnt[0]} belum`;
  renderDetail(); renderVocabTable();
}
function renderDetail(){
  const box=$('#sDetail'); if(!S.sel){ box.innerHTML='<p class="muted small">Pilih kana di grid untuk melihat detail</p>'; return; }
  const k=KANA_BY[S.sel], r=getSt('read',k.char), w=getSt('write',k.char);
  const lab=m=>['belum','belajar','kokoh'][m];
  box.innerHTML=`<div style="display:flex;gap:16px;align-items:center"><span class="big" lang="ja">${k.char}</span><div><b style="font-weight:500;font-size:20px">${esc(k.romaji)}</b><div class="small muted">${k.script}, ${GROUP_LABEL[k.group].toLowerCase()}</div></div></div>
  <h4>Baca</h4><dl>${k.group==='khusus'?'<dt>Tidak dikuis, hanya dilatih menulis</dt><dd></dd>':`<dt>Benar</dt><dd class="num">${r?r.right:0}</dd><dt>Salah</dt><dd class="num">${r?r.wrong:0}</dd><dt>Kotak SRS</dt><dd class="num">${r?r.box:0} dari 5</dd><dt>Penguasaan</dt><dd>${lab(mastery('read',k.char))}</dd>`}</dl>
  <h4>Tulis</h4><dl><dt>Benar</dt><dd class="num">${w?w.right:0}</dd><dt>Salah</dt><dd class="num">${w?w.wrong:0}</dd><dt>Kotak SRS</dt><dd class="num">${w?w.box:0} dari 5</dd><dt>Level panduan</dt><dd class="num">${w&&w.guideLevel||1} dari 5</dd><dt>Penguasaan</dt><dd>${lab(mastery('write',k.char))}</dd></dl>
  <div class="actions"><button class="btn sec" id="sWrite">Latih menulis</button>${k.group!=='khusus'?'<button class="btn sec" id="sQuiz">Kuis set ini</button>':''}</div>`;
  $('#sWrite').onclick=()=>go('write',{item:k.char});
  if($('#sQuiz')) $('#sQuiz').onclick=()=>{ settings.kanaSet={script:k.script,groups:[k.group]}; saveSettings(); go('quiz',{fresh:true}); };
}
function renderVocabTable(){
  if(!VOCAB.length){ $('#sVocab').innerHTML='<p class="muted small">Data kosakata belum tersedia</p>'; return; }
  const rows=catList().map(c=>{ const n=[0,0,0]; VOCAB.filter(v=>v.category===c).forEach(v=>n[mastery('vocab',v.id)]++); return [CATS[c],...n]; });
  const tot=rows.reduce((a,r)=>[a[0],a[1]+r[1],a[2]+r[2],a[3]+r[3]],['Total',0,0,0]);
  const wn=Object.values(DB.write.words).filter(answered).length;
  $('#sVocab').innerHTML=`<table><thead><tr><th>Kategori</th><th class="r">Kokoh</th><th class="r">Belajar</th><th class="r">Belum</th></tr></thead><tbody>
  ${rows.map(r=>`<tr><td>${r[0]}</td><td class="r">${r[3]}</td><td class="r">${r[2]}</td><td class="r">${r[1]}</td></tr>`).join('')}
  <tr><td><b style="font-weight:500">${tot[0]}</b></td><td class="r">${tot[3]}</td><td class="r">${tot[2]}</td><td class="r">${tot[1]}</td></tr></tbody></table>
  <p class="small muted" style="margin-top:8px">Kata yang pernah ditulis di level 5: ${wn}</p>`;
}
seg('#sMode',d=>{S.mode=d.m;renderStats();});
seg('#sScript',d=>{S.script=d.s;S.sel=null;renderStats();});
SCREENS.stats=()=>renderStats();
