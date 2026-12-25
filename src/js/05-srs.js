/* ============ SRS Leitner (semua jalur), tanpa tenggat ============ */
// state {box 0-5, due, right, wrong}. Benar: box+1. Salah: box 0. Interval hari per box.
const DAY=864e5, IV=[0,1,2,4,7,14];
// DB (in-memori) dan persist() ada di 01-store.js. 'wword' = menulis kata level 5 (key 'word:<id>')
const bucket=t=>t==='wword'?DB.write.words:DB[t].items;
const saveTrack=()=>persist();
const getSt=(t,id)=>bucket(t)[id];
const answered=st=>!!st&&(st.right+st.wrong)>0;
function ensureSt(t,id){ const b=bucket(t); if(!b[id]) b[id]={box:0,due:0,right:0,wrong:0}; return b[id]; }
function srsAnswer(t,id,ok){
  const st=ensureSt(t,id);
  if(ok){ st.box=Math.min(5,st.box+1); st.right++; } else { st.box=0; st.wrong++; }
  st.due=Date.now()+IV[st.box]*DAY; st.last=Date.now(); saveTrack(t); return st;
}
// penguasaan: 0 belum, 1 belajar, 2 kokoh
function mastery(t,id){ const st=getSt(t,id); if(!answered(st)) return 0; return st.box>=4?2:1; }
// urutan prioritas: siap diulang (paling lama siap dulu) -> baru (urutan kurikulum) -> sisanya (paling dekat siap)
function priority(t,ids){
  const now=Date.now(), due=[], fresh=[], rest=[];
  ids.forEach(id=>{ const st=getSt(t,id); if(!answered(st)) fresh.push(id); else if(st.due<=now) due.push(id); else rest.push(id); });
  const byDue=(a,b)=>getSt(t,a).due-getSt(t,b).due;
  return [...due.sort(byDue),...fresh,...rest.sort(byDue)];
}
function pickDeck(t,ids,n){ return shuffle(priority(t,ids).slice(0,n)); }
function nextId(t,ids,exclude){ const p=priority(t,ids); return p.find(id=>id!==exclude)||p[0]; }
// Lanjutkan latihan: kartu siap diulang dari level ini dan level di bawahnya, lalu kartu baru dari level ini
function continueDeck(t,L,n){
  const now=Date.now(), mine=levelItems(L,{quiz:true}).map(k=>k.char);
  const lower=LEVELS.filter(x=>x.script&&x.n<L.n).flatMap(x=>levelItems(x,{quiz:true}).map(k=>k.char));
  const due=[...mine,...lower].filter(id=>{const st=getSt(t,id);return answered(st)&&st.due<=now;}).sort((a,b)=>getSt(t,a).due-getSt(t,b).due);
  const fresh=[...mine,...lower].filter(id=>!answered(getSt(t,id)));
  const rest=priority(t,mine);
  const out=[]; [...due,...fresh,...rest].forEach(id=>{ if(out.length<n&&!out.includes(id)) out.push(id); });
  return shuffle(out);
}
// jalur tulis per kana: SRS + tangga level panduan
function writeSt(id){ const st=ensureSt('write',id); if(st.guideLevel==null) Object.assign(st,{guideLevel:1,clean:0,fail:0,hist:[]}); return st; }
function dueText(st){ return st.box===0?'ditawarkan lagi di sesi ini':`ditawarkan lagi paling cepat ${IV[st.box]} hari lagi`; }
