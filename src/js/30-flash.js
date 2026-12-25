/* ============ Mode 2: Flashcard (Salah / Benar) ============ */
const F={kind:'kana',queue:[],cur:null,done:0,wrongs:new Set(),total:0,sig:''};
function fCards(){
  if(F.kind==='vocab'){ const c=settings.vocab.cat, ids=VOCAB.filter(v=>c==='all'||v.category===c).map(v=>v.id); return {t:'vocab',ids}; }
  return {t:'read',ids:kanaSetItems({quiz:true,key:'flashSet'}).map(k=>k.char)};
}
function fNew(){ const {t,ids}=fCards(); F.queue=pickDeck(t,ids,10); F.total=F.queue.length; F.done=0; F.wrongs=new Set(); F.sig=F.kind+setSig()+settings.vocab.cat; $('#fNote').textContent='Salah: kartu ditawarkan lagi di sesi ini. Benar: naik satu kotak dan disimpan lebih lama sebelum ditawarkan lagi'; }
function fFace(id){
  if(F.kind==='vocab'){ const v=VOCAB_BY[id];
    return {front:`<div lang="ja" style="font-size:${v.writeKana.length>4?36:48}px;line-height:1.2">${esc(v.word)}</div>${v.kanji?`<div class="muted small">Tulisan kanji <span lang="ja">${esc(v.kanji)}</span></div>`:''}`,
      back:`<div style="font-size:26px;font-weight:500">${esc(v.romaji)}</div><div>${esc(v.meaning)}</div><div class="muted small">EN ${esc(v.en)}</div>`, label:v.word}; }
  const k=KANA_BY[id], tw=twinsOf(id).filter(c=>KANA_BY[c]&&KANA_BY[c].script===k.script);
  return {front:`<div lang="ja" style="font-size:${id.length>1?80:112}px;line-height:1">${id}</div>`,
    back:`<div style="font-size:36px;font-weight:500">${k.romaji}</div><div class="muted small">${k.script==='hiragana'?'Hiragana':'Katakana'} ${GROUP_LABEL[k.group].toLowerCase()}${tw.length?`, mirip <span lang="ja">${tw.join(' ')}</span>`:''}</div>`, label:id};
}
function renderFlash(){
  const card=$('#fCard');
  if(!F.queue.length){
    card.hidden=true; $('#fRate').hidden=true; if(F.total) Sync.soon();
    $('#fEnd').hidden=false;
    $('#fEnd').innerHTML=F.total?`<div class="word num">${F.total} kartu selesai</div><p class="muted" style="margin-bottom:24px">${F.wrongs.size?`${F.wrongs.size} kartu sempat salah dan sudah diulang sampai benar`:'Semua langsung benar'}</p><button class="btn" id="fAgain">Sesi baru</button>`:'<p class="empty">Tidak ada kartu di set ini</p>';
    if($('#fAgain')) $('#fAgain').onclick=()=>{fNew();renderFlash();};
    $('#fCount').textContent=''; return; }
  card.hidden=false; $('#fRate').hidden=false; $('#fEnd').hidden=true;
  F.cur=F.queue[0]; const f=fFace(F.cur);
  card.classList.remove('on'); $('#fFront').innerHTML=f.front; $('#fBack').innerHTML=f.back;
  $$('#fRate button').forEach(b=>b.disabled=true);
  $('#fCount').textContent=`Selesai ${F.done} dari ${F.total} · sisa antrean ${F.queue.length}`;
}
function fFlip(){ if(!F.cur||$('#fCard').hidden) return; $('#fCard').classList.toggle('on'); if($('#fCard').classList.contains('on')) $$('#fRate button').forEach(b=>b.disabled=false); }
function fRate(ok){
  if(!F.cur||$('#fRate button').disabled) return;
  const id=F.cur, t=F.kind==='vocab'?'vocab':'read', st=srsAnswer(t,id,ok), lab=fFace(id).label;
  F.queue.shift();
  if(ok){ F.done++; $('#fNote').innerHTML=`${jp(lab)} naik ke kotak ${st.box}, ${dueText(st)}`; }
  else { F.wrongs.add(id); F.queue.splice(Math.min(3,F.queue.length),0,id); $('#fNote').innerHTML=`${jp(lab)} kembali ke kotak 0, ditawarkan lagi di sesi ini`; }
  renderFlash();
}
$('#fCard').onclick=fFlip;
$('#fCard').onkeydown=e=>{ if(e.key==='Enter'||e.key===' '){ e.preventDefault(); fFlip(); } };
$$('#fRate [data-r]').forEach(b=>b.onclick=()=>fRate(b.dataset.r==='1'));
SCREENS.flash=(o)=>{
  if(o.vocabLevel&&VOCAB.length) F.kind='vocab';
  const hasV=VOCAB.length>0;
  $('#fKind').hidden=!hasV; $('#fKind').parentElement.hidden=!hasV; segSet('#fKind','k',F.kind);
  if(F.kind==='vocab'){ $('#fSet').innerHTML=vocabCatSelect('fCat'); $('#fCat').onchange=e=>{settings.vocab.cat=e.target.value;saveSettings();fNew();renderFlash();}; }
  else kanaPicker($('#fSet'),{key:'flashSet'},()=>{fNew();renderFlash();});
  if(o.fresh||o.vocabLevel||!F.total||F.sig!==F.kind+setSig()+settings.vocab.cat) fNew();
  renderFlash();
};
seg('#fKind',d=>{F.kind=d.k;SCREENS.flash({fresh:true});});
