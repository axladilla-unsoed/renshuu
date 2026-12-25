/* ============ Mode 1: Kuis kana (10 kartu + ringkasan) ============ */
const Q={dir:settings.quizDir||'type',i:0,score:0,deck:[],missed:[],sig:'',answered:false};
const setSig=()=>JSON.stringify(settings.kanaSet);
function newDeck(cont){
  const ids=cont?null:kanaSetItems({quiz:true}).map(k=>k.char);
  Q.deck=(cont?continueDeck('read',cont,10):pickDeck('read',ids,10)).map(c=>KANA_BY[c]);
  Q.i=0;Q.score=0;Q.missed=[];Q.sig=setSig();Q.answered=false;
}
// pengecoh: pasangan kembar (aksara sama) dulu, lalu acak dari set yang sama
function opts(k){
  const tw=twinsOf(k.char).filter(c=>KANA_BY[c]&&KANA_BY[c].script===k.script&&KANA_BY[c].romaji!==k.romaji);
  const pool=KANA.filter(x=>x.script===k.script&&x.group===k.group&&x.char!==k.char&&x.romaji!==k.romaji&&!tw.includes(x.char));
  const pick=[]; [...shuffle(tw),...shuffle(pool).map(x=>x.char)].forEach(c=>{ if(pick.length<3&&!pick.some(p=>ROM(p)===ROM(c))) pick.push(c); });
  return shuffle([k.char,...pick]);
}
const acceptRomaji=k=>k.char==='を'||k.char==='ヲ'?['wo','o']:[k.romaji];
function renderQuiz(){
  const n=Q.deck.length;
  if(!n){ $('#qBox').innerHTML='<p class="empty">Set ini tidak berisi kana yang bisa dikuis. Pilih kelompok lain</p>'; return; }
  if(Q.i>=n){ Sync.soon();
    $('#qBox').innerHTML=`<div class="counter"><span>Sesi selesai</span></div><div class="word num">${Q.score} dari ${n}</div>
    <div class="sum">${Q.missed.length?`<p class="small muted" style="margin-top:16px">Belum tepat, akan ditawarkan lagi lebih dulu</p><ul>${Q.missed.map(k=>`<li><span lang="ja">${k.char}</span><span>${k.romaji}</span></li>`).join('')}</ul>`:'<p class="small muted" style="margin:16px 0 24px">Semua benar</p>'}</div>
    <button class="btn" id="qAgain">Sesi baru</button>`;
    $('#qAgain').onclick=()=>{newDeck();renderQuiz();}; $('#qAgain').focus(); return; }
  const k=Q.deck[Q.i], head=`<div class="counter num"><span>Kartu ${Q.i+1} dari ${n}</span><span>Benar ${Q.score}</span></div>`;
  Q.answered=false;
  if(Q.dir==='type'){
    $('#qBox').innerHTML=head+`<div class="glyph" lang="ja">${k.char}</div><input class="ans" id="qIn" placeholder="Romaji" autocomplete="off" autocapitalize="off" spellcheck="false" aria-label="Ketik romaji"><div class="fb" id="qFb"></div>`;
    $('#qIn').onkeydown=e=>{ if(e.key!=='Enter')return; e.preventDefault(); if(Q.answered){Q.i++;renderQuiz();return;}
      const a=normR($('#qIn').value); if(!a) return; qAns(acceptRomaji(k).some(r=>normR(r)===a),k); };
    $('#qIn').focus();
  } else {
    $('#qBox').innerHTML=head+`<div class="word" style="margin-bottom:24px">${k.romaji}</div><div class="choices">${opts(k).map(o=>`<button data-c="${o}"><span lang="ja">${o}</span></button>`).join('')}</div><div class="fb" id="qFb"></div>`;
    $$('#qBox .choices button').forEach(b=>b.onclick=()=>{ if(Q.answered) return;
      $$('#qBox .choices button').forEach(x=>{x.disabled=true;x.insertAdjacentHTML('beforeend',`<small>${ROM(x.dataset.c)}</small>`);if(x.dataset.c===k.char)x.classList.add('right');});
      if(b.dataset.c!==k.char)b.classList.add('wrong'); qAns(b.dataset.c===k.char,k,b.dataset.c); });
  }
}
function qAns(ok,k,picked){
  Q.answered=true; if(ok)Q.score++; else Q.missed.push(k);
  const st=srsAnswer('read',k.char,ok);
  const tw=twinsOf(k.char).filter(c=>KANA_BY[c]&&KANA_BY[c].script===k.script);
  const wrongPick=picked&&picked!==k.char?`<dt>Kamu memilih</dt><dd><span lang="ja">${picked}</span> = ${ROM(picked)}</dd>`:'';
  $('#qFb').innerHTML=`<div class="head ${ok?'':'no'}">${ok?'<span class="mk" lang="ja">○</span>Benar':'× Belum tepat'}</div><dl><dt>Jawaban</dt><dd><span lang="ja">${k.char}</span> = ${k.romaji}${k.char==='を'||k.char==='ヲ'?' (sebagai partikel dibaca o)':''}</dd>${wrongPick}${tw.length?`<dt>Mirip dengan</dt><dd>${tw.map(c=>`<span lang="ja">${c}</span> ${ROM(c)}`).join(' · ')}</dd>`:''}${st?`<dt>Kotak SRS</dt><dd class="num">${st.box} dari 5</dd>`:''}</dl><div class="actions"><button class="btn" id="qNext">Lanjut</button></div>`;
  $('#qFb').classList.add('show'); $('#qNext').onclick=()=>{Q.i++;renderQuiz();}; if(Q.dir==='pick')$('#qNext').focus();
}
SCREENS.quiz=(o)=>{
  kanaPicker($('#qSet'),{},()=>{newDeck();renderQuiz();});
  segSet('#qDir','d',Q.dir);
  if(o.continueLevel){ newDeck(o.continueLevel); $('#qLede').textContent=`Lanjutan dari level ${String(o.continueLevel.n).padStart(2,'0')}: kartu yang siap diulang dulu, lalu kartu baru`; }
  else { $('#qLede').textContent='Sesi 10 kartu dari set yang dipilih. Kartu yang siap diulang didahulukan'; if(o.fresh||!Q.deck.length||Q.sig!==setSig()) newDeck(); }
  renderQuiz();
};
seg('#qDir',d=>{Q.dir=d.d;settings.quizDir=d.d;saveSettings();newDeck();renderQuiz();});
