/* ============ Beranda (tanpa tenggat) ============ */
// persentase kokoh/belajar per level; kana: rata-rata jalur baca dan tulis, kosakata: jalur kosakata
function levelStats(L){
  if(L.soon) return {k:0,b:0};
  const M=typeof mastery==='function'?mastery:()=>0;
  let k=0,b=0,n=0;
  const add=m=>{ n++; if(m===2)k++; else if(m===1)b++; };
  if(L.vocab){ VOCAB.forEach(v=>add(M('vocab',v.id))); }
  else { levelItems(L,{quiz:true}).forEach(it=>add(M('read',it.char))); levelItems(L).forEach(it=>add(M('write',it.char))); }
  return n?{k:Math.round(k*100/n),b:Math.round(b*100/n),kr:k/n}:{k:0,b:0,kr:0};
}
function recLevel(){ return LEVELS.find(L=>!L.soon&&!(L.vocab&&!VOCAB.length)&&levelStats(L).kr<0.8)||LEVELS[0]; }
function levelDesc(L){
  if(L.soon) return 'Fase 2, belum tersedia';
  if(L.vocab) return VOCAB.length?`${VOCAB.length} kata, ${new Set(VOCAB.map(v=>v.category)).size} kategori`:'Data kosakata belum tersedia';
  const n=levelItems(L).length, sp=levelItems(L).filter(k=>k.group==='khusus').map(k=>k.char).join(' ');
  return `${n} kana${sp?', termasuk '+sp:''}`;
}
function applyLevelSet(L){ if(L.script){ ['kanaSet','flashSet','writeSet'].forEach(key=>settings[key]={script:L.script,groups:L.groups.slice()}); saveSettings(); } }
let openLevel=null;
SCREENS.home=()=>{
  const R=recLevel();
  $('#hWhat').innerHTML=`<b>Lanjut di level ${String(R.n).padStart(2,'0')}, ${esc(R.t)}</b><span>Kartu yang siap diulang didahulukan, lalu kartu baru. Tidak ada jadwal wajib, berhenti kapan saja</span>`;
  $('#hGo').onclick=()=>{ if(R.vocab) go('vocab',{continueLevel:R}); else { applyLevelSet(R); go('quiz',{continueLevel:R}); } };
  $('#toc').innerHTML=LEVELS.map((L,i)=>{ const st=levelStats(L), here=L===R;
    return `<li class="${here?'here':''} ${L.soon?'soon':''}" data-i="${i}">
    <div class="row" ${L.soon?'aria-disabled="true"':'tabindex="0" role="button" aria-expanded="'+(openLevel===i)+'"'}>
    <span class="n num">${String(L.n).padStart(2,'0')}</span>
    <span class="t">${esc(L.t)}<small>${here?'Lanjut di sini · ':''}${esc(levelDesc(L))}</small></span>
    <span class="s" lang="ja">${L.s}</span>
    <span class="p"><span class="prog"><i class="k" style="width:${st.k}%"></i><i class="b" style="width:${st.b}%"></i></span><div class="pct num">${st.k}% kokoh · ${st.b}% belajar</div></span>
    </div>${openLevel===i?modesFor(L):''}</li>`; }).join('');
  $$('#toc li').forEach(li=>{ const i=+li.dataset.i, L=LEVELS[i]; if(L.soon) return;
    const row=li.querySelector('.row'), tog=()=>{ openLevel=openLevel===i?null:i; SCREENS.home(); };
    row.onclick=tog; row.onkeydown=e=>{ if(e.key==='Enter'||e.key===' '){ e.preventDefault(); tog(); } };
    li.querySelectorAll('[data-mode]').forEach(b=>b.onclick=e=>{ e.stopPropagation(); const m=b.dataset.mode;
      if(L.vocab){ if(m==='write') go('write',{word:true}); else go(m,{vocabLevel:true,fresh:true}); }
      else { applyLevelSet(L); go(m,{fresh:true}); } });
  });
};
function modesFor(L){
  const list=L.vocab?[['vocab','Kuis kosakata'],['flash','Flashcard'],['write','Menulis kata']]:[['quiz','Kuis kana'],['flash','Flashcard'],['write','Menulis']];
  const av=list.filter(([m])=>SCREENS[m]&&!(L.vocab&&!VOCAB.length));
  return `<div class="modes"><span>Pilih mode</span>${av.length?av.map(([m,t])=>`<button class="btn sec" data-mode="${m}">${t}</button>`).join(''):'<span>Belum ada mode untuk level ini</span>'}</div>`;
}
