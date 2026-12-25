/* ============ Tentang: sinkron, cadangan, reset ============ */
SCREENS.about=()=>{
  const g=s=>KANA.filter(k=>k.script===s).length;
  $('#aCounts').innerHTML=`<li>${KANA.length} kana: ${g('hiragana')} hiragana dan ${g('katakana')} katakana, termasuk dakuten, youon, っ, ッ dan ー</li>
  <li>${Object.keys(KVG).length} karakter dengan ${Object.values(KVG).reduce((n,a)=>n+a.length,0)} data goresan</li>
  <li>${VOCAB.length} kata JLPT N5 dalam ${catList().length} kategori</li>`;
  $('#aConfirm').hidden=true; $('#aDone').textContent='';
  $('#aNote').hidden=!STATE_NOTE; $('#aNote').textContent=STATE_NOTE;
  aboutSyncStatus();
};
$('#aSyncNow').onclick=async()=>{ const b=$('#aSyncNow'); b.disabled=true; $('#aSync').textContent='Sedang sinkron'; await Sync.run(); b.disabled=false; aboutSyncStatus(); };
const ymd=d=>`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;
$('#aExport').onclick=()=>{
  persist();
  const out=Object.assign({app:'renshuu',exportedAt:new Date().toISOString()},ST);
  const url=URL.createObjectURL(new Blob([JSON.stringify(out)],{type:'application/json'}));
  const a=document.createElement('a'); a.href=url; a.download=`renshuu-cadangan-${ymd(new Date())}.json`;
  document.body.appendChild(a); a.click(); a.remove(); setTimeout(()=>URL.revokeObjectURL(url),1000);
  $('#aBackupMsg').textContent=`Cadangan diunduh: ${Object.keys(ST.items).length} catatan`;
};
$('#aImport').onclick=()=>{ $('#aFile').value=''; $('#aFile').click(); };
$('#aFile').onchange=async e=>{
  const f=e.target.files&&e.target.files[0]; if(!f) return;
  const msg=$('#aBackupMsg');
  try{
    if(f.size>5*1024*1024) throw new Error('file lebih dari 5 MB');
    let obj; try{ obj=JSON.parse(await f.text()); }catch(err){ throw new Error('bukan file JSON'); }
    const inc=validState(obj);
    persist();
    const prev=ST.items, keys=Object.keys(inc.items), same=keys.filter(k=>prev[k]&&prev[k].updatedAt===inc.items[k].updatedAt).length;
    absorbState(inc);
    const used=keys.filter(k=>ST.items[k]===inc.items[k]).length, skip=keys.length-used-same;
    msg.textContent=`Dipulihkan dari ${f.name}: ${used} catatan diperbarui, ${same} sudah sama`+(skip?`, ${skip} dilewati karena catatan di perangkat ini lebih baru atau sudah direset`:'');
    Sync.soon();
  }catch(err){ msg.textContent=`File tidak bisa dipulihkan: ${err.message}`; }
};
$('#aReset').onclick=()=>{ $('#aConfirm').hidden=false; $('#aYes').focus(); };
$('#aNo').onclick=()=>{ $('#aConfirm').hidden=true; };
$('#aYes').onclick=()=>{
  resetProgress();
  $('#aConfirm').hidden=true; $('#aDone').textContent='Semua progress sudah dihapus';
  Sync.soon();
};
