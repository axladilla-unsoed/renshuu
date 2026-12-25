/* ============ Mode 4: Kuis kosakata (10 kartu) ============ */
const VQ={i:0,score:0,deck:[],missed:[],answered:false,sig:'',forms:[]};
const vs=()=>settings.vocab;
const vSig=()=>JSON.stringify([vs().cat,vs().due,vs().dir,vs().form]);
const formLabel={sopan:'Sopan',kasual:'Kasual'};
// contoh kalimat: label sumber di bawah tiap kalimat
const exSrc=x=>x.source==='ai'?'Dibuat AI':x.romajiAI?'Tatoeba, romaji dibuat AI':'Tatoeba';
const exHtml=x=>`<div class="ex"><p lang="ja">${esc(x.ja)}</p><p>${esc(x.romaji)}</p><p class="muted">EN ${esc(x.en)}</p><p>ID ${esc(x.id)}</p><p class="exsrc">${exSrc(x)}</p></div>`;
function examplesHtml(v){
  const xs=v.examples||[]; if(!xs.length) return '';
  const rest=xs.slice(1);
  return exHtml(xs[0])+(rest.length?`<button class="exmore" type="button" aria-expanded="false" aria-controls="exRest">Contoh lain (${rest.length})<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg></button><div id="exRest" hidden>${rest.map(exHtml).join('')}</div>`:'');
}
function vIds(){ const c=vs().cat; return VOCAB.filter(v=>c==='all'||v.category===c).map(v=>v.id); }
function vNewDeck(cont){
  let ids;
  if(cont){ // lanjutan: yang siap diulang dari semua kata dulu, lalu kata baru dari kategori terpilih
    const now=Date.now(), all=VOCAB.map(v=>v.id);
    const due=all.filter(id=>{const st=getSt('vocab',id);return answered(st)&&st.due<=now;}).sort((a,b)=>getSt('vocab',a).due-getSt('vocab',b).due);
    const fresh=[...vIds(),...all].filter(id=>!answered(getSt('vocab',id)));
    ids=[]; [...due,...fresh,...priority('vocab',all)].forEach(id=>{ if(ids.length<10&&!ids.includes(id)) ids.push(id); }); ids=shuffle(ids);
  } else ids=vs().due?pickDeck('vocab',vIds(),10):shuffle(vIds()).slice(0,10);
  VQ.deck=ids.map(id=>VOCAB_BY[id]); VQ.forms=VQ.deck.map(v=>!v.casual?'sopan':vs().form==='acak'?(Math.random()<.5?'sopan':'kasual'):vs().form);
  VQ.i=0;VQ.score=0;VQ.missed=[];VQ.sig=vSig();
}
const formRomaji=(v,f)=>f==='kasual'&&v.casual?v.casual:v.romaji;
const formKana=(v,f)=>f==='kasual'&&v.wordCasual?v.wordCasual:v.word;
function renderVocab(){
  const n=VQ.deck.length;
  if(!n){ $('#vBox').innerHTML='<p class="empty">Kategori ini kosong</p>'; return; }
  if(VQ.i>=n){ Sync.soon();
    $('#vBox').innerHTML=`<div class="counter"><span>Sesi selesai</span></div><div class="word num">${VQ.score} dari ${n}</div>
    <div class="sum">${VQ.missed.length?`<p class="small muted" style="margin-top:16px">Belum tepat, akan ditawarkan lagi lebih dulu</p><ul>${VQ.missed.map(v=>`<li><span>${esc(v.meaning)}</span><span>${esc(v.romaji)}</span></li>`).join('')}</ul>`:'<p class="small muted" style="margin:16px 0 24px">Semua benar</p>'}</div>
    <button class="btn" id="vAgain">Sesi baru</button>`;
    $('#vAgain').onclick=()=>{vNewDeck();renderVocab();}; $('#vAgain').focus(); return; }
  const v=VQ.deck[VQ.i], f=VQ.forms[VQ.i];
  const counter=`<div class="counter num"><span>Kartu ${VQ.i+1} dari ${n}</span><span>${v.casual?'Bentuk '+f:''}</span></div>`;
  VQ.answered=false;
  if(vs().dir==='prod'){
    $('#vBox').innerHTML=counter+`<div class="qhint">Dalam bahasa Jepang${v.casual?`, bentuk ${f}`:''}</div><div class="word">${esc(v.meaning)}</div><div class="en small muted">EN ${esc(v.en)}</div>
    <input class="ans" id="vIn" placeholder="Romaji" autocomplete="off" autocapitalize="off" spellcheck="false" aria-label="Ketik romaji"><div class="fb" id="vFb"></div>`;
    $('#vIn').onkeydown=e=>{ if(e.key!=='Enter')return; e.preventDefault(); if(VQ.answered){VQ.i++;renderVocab();return;}
      const raw=$('#vIn').value, a=normR(raw); if(!a) return;
      const okT=a===normR(formRomaji(v,f));
      const otherF=f==='kasual'?'sopan':'kasual', okO=!!v.casual&&a===normR(formRomaji(v,otherF));
      const twin=!okT&&!okO&&VOCAB.find(x=>x!==v&&x.meaning===v.meaning&&(a===normR(x.romaji)||(x.casual&&a===normR(x.casual))));
      const note=okO?`Kamu menulis bentuk ${otherF}. Tetap dihitung benar`:twin?`Kamu menulis ${esc(twin.romaji)} (${esc(twin.en)}), kata lain dengan arti Indonesia yang sama. Tetap dihitung benar`:'';
      vAns(okT||okO||!!twin,v,f,note,raw); };
    $('#vIn').focus();
  } else {
    const same=x=>x.meaning===v.meaning;
    let pool=shuffle(VOCAB.filter(x=>x!==v&&x.type===v.type&&!same(x)&&(vs().cat==='all'||x.category===v.category)));
    if(pool.length<3) pool=pool.concat(shuffle(VOCAB.filter(x=>x!==v&&x.type===v.type&&!same(x)&&!pool.includes(x))));
    if(pool.length<3) pool=pool.concat(shuffle(VOCAB.filter(x=>x!==v&&!same(x)&&!pool.includes(x))));
    const picks=[]; pool.forEach(x=>{ if(picks.length<3&&!picks.some(p=>p.meaning===x.meaning)) picks.push(x); });
    const o=shuffle([v,...picks]);
    $('#vBox').innerHTML=counter+`<div class="qhint">Apa artinya</div><div class="word" style="margin-bottom:24px">${esc(formRomaji(v,f))}</div><div class="choices txt">${o.map(x=>`<button data-id="${x.id}"><span>${esc(x.meaning)}</span></button>`).join('')}</div><div class="fb" id="vFb"></div>`;
    $$('#vBox .choices button').forEach(b=>b.onclick=()=>{ if(VQ.answered) return;
      $$('#vBox .choices button').forEach(x=>{const w=VOCAB_BY[x.dataset.id];x.disabled=true;x.insertAdjacentHTML('beforeend',`<small>${esc(formRomaji(w,f))}</small>`);if(w===v)x.classList.add('right');});
      const pick=VOCAB_BY[b.dataset.id], ok=pick===v||pick.meaning===v.meaning||v.altMeanings.includes(pick.meaning);
      if(!ok)b.classList.add('wrong'); vAns(ok,v,f,'',undefined); });
  }
}
function vAns(ok,v,f,extra,raw){
  VQ.answered=true; if(ok)VQ.score++; else VQ.missed.push(v);
  const st=srsAnswer('vocab',v.id,ok);
  $('#vFb').innerHTML=`<div class="head ${ok?'':'no'}">${ok?'<span class="mk" lang="ja">○</span>Benar':'× Belum tepat'}</div>
  ${extra?`<p class="small muted" style="margin-top:4px">${extra}</p>`:''}
  <dl><dt>Arti</dt><dd>${esc(v.meaning)}${v.altMeanings.length?` <span class="muted">(juga: ${esc(v.altMeanings.join(', '))})</span>`:''}</dd>
  ${v.casual?`<dt>Sopan</dt><dd>${esc(v.romaji)} · ${jp(v.word)}</dd><dt>Kasual</dt><dd>${esc(v.casual)} · ${jp(v.wordCasual)}</dd>`:`<dt>Romaji</dt><dd>${esc(v.romaji)} · ${jp(v.word)}</dd>`}
  ${v.kanji?`<dt>Kanji</dt><dd>${jp(v.kanji)}</dd>`:''}
  <dt>Inggris</dt><dd>${esc(v.en)}</dd>
  ${raw!==undefined?`<dt>Ketikanmu</dt><dd class="muted">${esc(raw)||'kosong'} → ${esc(normR(raw))||'kosong'} (target ${esc(normR(formRomaji(v,f)))})</dd>`:''}
  <dt>Kotak SRS</dt><dd class="num">${st.box} dari 5, ${dueText(st)}</dd></dl>
  ${v.note?`<p class="small muted" style="margin-top:8px">Catatan data: ${esc(v.note)}</p>`:''}
  ${examplesHtml(v)}
  <p class="src">${esc(v.source)}. Kata, arti Inggris dan kalimat bertanda Tatoeba dari OpenJLPT (JMdict, Tatoeba). Arti Indonesia diterjemahkan dari arti Inggris. Romaji kalimat Tatoeba dibuat otomatis dari furigana. Kalimat bertanda Dibuat AI ditulis AI dengan huruf kana saja</p>
  <div class="actions"><button class="btn" id="vNext">Lanjut</button></div>`;
  const more=$('#vFb .exmore'); if(more) more.onclick=()=>{ const open=more.getAttribute('aria-expanded')!=='true'; more.setAttribute('aria-expanded',open); $('#exRest').hidden=!open; };
  $('#vFb').classList.add('show'); $('#vNext').onclick=()=>{VQ.i++;renderVocab();}; if(vs().dir==='rec')$('#vNext').focus();
}
function vocabToolbar(){
  $('#vCatBox').innerHTML=vocabCatSelect('vCat');
  $('#vCat').onchange=e=>{vs().cat=e.target.value;saveSettings();vNewDeck();renderVocab();};
  $('#vDue').checked=vs().due; segSet('#vDir','d',vs().dir); segSet('#vForm','f',vs().form);
}
$('#vDue').onchange=e=>{vs().due=e.target.checked;saveSettings();vNewDeck();renderVocab();};
seg('#vDir',d=>{vs().dir=d.d;saveSettings();vNewDeck();renderVocab();});
seg('#vForm',d=>{vs().form=d.f;saveSettings();vNewDeck();renderVocab();});
SCREENS.vocab=(o)=>{
  if(!VOCAB.length){ $('#vBox').innerHTML='<p class="empty">Data kosakata belum tersedia</p>'; return; }
  if(!catList().includes(vs().cat)&&vs().cat!=='all'){ vs().cat=catList()[0]; saveSettings(); }
  vocabToolbar();
  if(o.continueLevel){ vNewDeck(true); $('#vLede').textContent='Lanjutan: kata yang siap diulang dulu, lalu kata baru dari kategori terpilih'; }
  else { $('#vLede').textContent=`${VOCAB.length} kata JLPT N5 dari OpenJLPT. Sesi 10 kartu`; if(o.fresh||!VQ.deck.length||VQ.sig!==vSig()) vNewDeck(); }
  renderVocab();
};
