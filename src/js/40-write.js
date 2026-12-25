/* ============ Mode 3: Menulis berlevel panduan ============ */
const LVDESC={
  1:'Jiplak. Bentuk tampil tipis, goresan diminta satu per satu dengan nomor, titik awal dan panah arah. Tombol putar menampilkan contoh gerakan',
  2:'Garis titik-titik dan nomor urut, tanpa panah. Urutan dan arah tetap diperiksa',
  3:'Hanya titik awal dan nomor setiap goresan. Bentuk ditulis sendiri, urutan dan arah diperiksa',
  4:'Kotak kosong, contoh disembunyikan (boleh diintip). Bentuk diperiksa setelah selesai, urutan tidak. Kalau ada yang salah, perbaiki dengan undo atau hapus goresan merah, lalu periksa lagi',
  5:'Tanpa panduan, menulis kata dari romaji. Diperiksa otomatis, lalu kamu menilai sendiri',
};
const TOL={1:20,2:16,3:14,4:12,5:12};
const W={item:null,lvl:1,word:null,cellIdx:0,strokeIdx:0,cells:[],rejects:0,done:false,recorded:false,peeked:false,peekOk:false};
const official=id=>getSt('write',id)?.guideLevel||1;
const itemCells=id=>[...id];
const isSmallCell=ch=>SMALL.includes(ch);
const writeIds=()=>kanaSetItems({key:'writeSet'}).map(k=>k.char);

/* ---------- unit kata level 5 ---------- */
// pecah kata kana menjadi unit item (youon = 2 karakter, sisanya 1)
function units(s){ const a=[...s],out=[]; for(let i=0;i<a.length;i++){ const two=a[i]+(a[i+1]||''); if(a[i+1]&&'ゃゅょャュョ'.includes(a[i+1])&&KANA_BY[two]){out.push(two);i++;} else out.push(a[i]); } return out; }
const wordReady=v=>units(v.writeKana).every(u=>KANA_BY[u]&&official(u)>=4)&&[...v.writeKana].every(c=>KVG[c]);
function eligibleWords(){ return VOCAB.filter(wordReady); }
function pickWord(prefer){
  const el=eligibleWords(); if(!el.length) return null;
  const withK=prefer?el.filter(v=>v.writeKana.includes(prefer)):[];
  const pool=(withK.length?withK:el).map(v=>v.id);
  return VOCAB_BY[nextId('wword',pool,W.word&&W.word.id)];
}

/* ---------- UI pemilih ---------- */
// grid kana sesuai filter Menulis: warna = penguasaan menulis, angka = level panduan resmi
// grid hanya romaji (tanpa huruf kana) supaya pemilihan tidak membocorkan bentuk yang akan ditulis
const gridRomaji=r=>r.replace('pemanjang','panjang');
function writeCell(k){
  if(!k) return '<div class="k" aria-hidden="true"></div>';
  const lv=official(k.char), cur=k.char===W.item, r=gridRomaji(k.romaji), sp=r.indexOf(' ');
  const lab=sp>0?`${esc(r.slice(0,sp))}<small>${esc(r.slice(sp+1))}</small>`:esc(r);
  return `<button class="k m${mastery('write',k.char)} ${cur?'sel':''}" data-c="${k.char}" aria-pressed="${cur}" aria-label="${esc(k.romaji)}, ${k.script}, level ${lv}"><i class="lvn num">${lv}</i><span class="ro">${lab}</span></button>`;
}
function fillItemSelect(){
  const ids=writeIds(); if(!ids.includes(W.item)) W.item=nextId('write',ids);
  const s=kset('writeSet'), its=KANA.filter(k=>k.script===s.script);
  $('#wGrid').innerHTML=['dasar','dakuten','youon','khusus'].filter(g=>s.groups.includes(g)).map(g=>{
    const items=its.filter(k=>k.group===g), cells=g==='dasar'?gojuonCells(items):items;
    return `<p class="ghead">${GROUP_LABEL[g]}</p><div class="kgrid ${g==='youon'||g==='khusus'?'c3':''}">${cells.map(writeCell).join('')}</div>`;
  }).join('');
  $$('#wGrid button.k').forEach(b=>b.onclick=()=>pickItem(b.dataset.c));
  const k=KANA_BY[W.item];
  $('#wCur').innerHTML=k?`<b>${esc(k.romaji)}</b><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg><small>${k.script}</small>`:'Pilih kana';
  $('#wCur').setAttribute('aria-label',k?`Pilih kana, sekarang ${k.romaji} ${k.script}`:'Pilih kana');
}
function pickItem(id){ W.item=id; W.lvl=official(id); W.word=null; fillItemSelect(); renderWrite(); closePick(); }
function openPick(){ document.body.classList.add('wpick-open'); $('#wPickBg').hidden=false; const s=$('#wGrid .k.sel'); s&&s.focus(); }
function closePick(){ document.body.classList.remove('wpick-open'); $('#wPickBg').hidden=true; }
$('#wCur').onclick=openPick; $('#wPickClose').onclick=closePick; $('#wPickBg').onclick=closePick;
addEventListener('keydown',e=>{ if(e.key==='Escape'&&document.body.classList.contains('wpick-open')) closePick(); });
$('#wNextItem').onclick=()=>pickItem(nextId('write',writeIds(),W.item));
$('#wLv').innerHTML=[1,2,3,4,5].map(n=>`<button data-l="${n}" aria-label="Level ${n}">${n}</button>`).join('');
$$('#wLv button').forEach(b=>b.onclick=()=>{W.lvl=+b.dataset.l;W.word=null;renderWrite();});
segSet('#wTol','t',settings.tol);
seg('#wTol',d=>{settings.tol=+d.t;saveSettings();});
$('#wShowRef').onchange=()=>{const on=$('#wShowRef').checked;$('#wRef').style.visibility=on?'visible':'hidden';if(on&&!W.recorded)W.peeked=true;};
// <=820px (HP dan tablet tegak): level ke atas kartu, tangga level ke bawah kartu (setelah toleransi)
const mqMobile=matchMedia('(max-width:820px)');
function placeLevelPicker(){ const m=mqMobile.matches;
  (m?$('#wLvTop'):$('#wLvHome')).appendChild($('#wLvWrap'));
  (m?$('#wLadderBelow'):$('#wLadderHome')).appendChild($('#wLadderBox'));
  if(!m) closePick(); }
mqMobile.addEventListener('change',placeLevelPicker); placeLevelPicker();

/* ---------- pencocokan goresan ---------- */
const sampler=document.createElementNS(NS,'path'); const hs=document.createElementNS(NS,'svg'); hs.setAttribute('aria-hidden','true'); hs.style.cssText='position:absolute;width:0;height:0'; hs.appendChild(sampler); document.body.appendChild(hs);
const N=24, tcache={};
function tpts(d){ if(tcache[d])return tcache[d]; sampler.setAttribute('d',d); const L=sampler.getTotalLength(),o=[]; for(let i=0;i<N;i++){const p=sampler.getPointAtLength(L*i/(N-1));o.push([p.x,p.y]);} return tcache[d]=o; }
function resample(pts){ const sg=[0]; for(let i=1;i<pts.length;i++)sg.push(sg[i-1]+Math.hypot(pts[i][0]-pts[i-1][0],pts[i][1]-pts[i-1][1])); const L=sg.at(-1)||1,o=[]; let j=1; for(let i=0;i<N;i++){const t=L*i/(N-1); while(j<sg.length-1&&sg[j]<t)j++; const a=pts[j-1],b=pts[j]||pts[j-1],u=(t-sg[j-1])/((sg[j]-sg[j-1])||1); o.push([a[0]+(b[0]-a[0])*u,a[1]+(b[1]-a[1])*u]);} return o; }
const md=(a,b)=>a.reduce((s,p,i)=>s+Math.hypot(p[0]-b[i][0],p[1]-b[i][1]),0)/N;
function cmp(user,d){ const u=resample(user),t=tpts(d); return {fwd:md(u,t),rev:md(u,[...t].reverse())}; }
const startOf=d=>tpts(d)[0], midOf=d=>tpts(d)[Math.floor(N/2)];

/* ---------- render ---------- */
const cellsNow=()=>W.lvl===5?(W.word?[...W.word.writeKana]:[]):itemCells(W.item);
function renderWrite(){
  clearTimeout(W.t);
  W.cellIdx=0;W.strokeIdx=0;W.rejects=0;W.done=false;W.recorded=false;W.peeked=false;W.peekOk=false;$('#wShowRef').checked=false;$('#wRef').style.visibility='hidden';
  const k=KANA_BY[W.item], off=official(W.item);
  if(W.lvl===5&&!W.word) W.word=pickWord(W.item);
  $$('#wLv button').forEach(b=>{b.classList.toggle('on',+b.dataset.l===W.lvl);b.classList.toggle('official',+b.dataset.l===off);b.setAttribute('aria-pressed',+b.dataset.l===W.lvl);});
  $('#wLvDesc').textContent=LVDESC[W.lvl];
  $('#wLvNote').textContent=W.lvl===5?'Level 5 dicatat per kata':W.lvl===off?`Level resmi ${W.item}. Hasil dicatat ke tangga level`:`Latihan saja. Level resmi ${W.item} adalah ${off} (titik di bawah tombol)`;
  $('#wAnim').style.display=W.lvl===1?'':'none';
  $('#wRefBox').style.display=W.lvl===4?'':'none';
  $('#wRef').innerHTML=itemCells(W.item).map((ch,i,a)=>{ const s=a.length>1?.5:1, x=a.length>1?i*54.5:0, y=a.length>1?27:0;
    return `<g transform="translate(${x},${y}) scale(${s})">${KVG[ch].map(d=>`<path d="${d}" fill="none" stroke="#5e554a" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>`).join('')}</g>`; }).join('');
  const box=$('#wCells'); box.innerHTML='';
  if(W.lvl===5&&!W.word){
    box.className='cells';
    $('#wQ').innerHTML=`Level 5<b>Belum ada kata</b>`;
    const msg=!VOCAB.length?'Level 5 aktif setelah data kosakata tersedia':'Level 5 aktif untuk kata yang semua kananya sudah mencapai level panduan 4. Naikkan level kana lewat latihan level 1 sampai 4 dulu';
    box.innerHTML=`<p class="empty" style="padding:48px 0;text-align:center">${msg}</p>`;
    W.cells=[]; verdict('',''); $('#wAct').innerHTML=''; ladder(); return;
  }
  const g=k.group==='khusus'?(k.char==='ー'?'tanda pemanjang vokal katakana':`${k.script}, ditulis kecil`):k.group==='youon'?'youon, kana kedua ditulis kecil':k.script;
  $('#wQ').innerHTML=W.lvl===5?`Tulis kata<b>${esc(W.word.writeRomaji)}</b>${esc(W.word.meaning)}<span class="en">EN ${esc(W.word.en)}</span>`:`Tulis<b>${esc(k.romaji)}</b>${g}`;
  const cs=cellsNow(); box.className='cells'+(cs.length>2?' multi many':cs.length>1?' multi':'');
  W.cells=cs.map((ch,ci)=>{
    const el=document.createElement('div'); el.className='cell';
    const gg=document.createElementNS(NS,'svg'); gg.setAttribute('viewBox','0 0 109 109');
    const cv=document.createElement('canvas'); cv.setAttribute('aria-label',`Kotak menulis ${ci+1}`);
    const mk=document.createElementNS(NS,'svg'); mk.setAttribute('viewBox','0 0 109 109');
    el.append(gg,cv,mk); box.appendChild(el);
    const c={ch,el,g:gg,cv,mk,ctx:cv.getContext('2d'),strokes:[],acc:[],small:isSmallCell(ch)};
    setupCanvas(c); return c;
  });
  refreshGuides();
  verdict('', W.lvl<=3?'Mulai dari goresan 1, ikuti nomor dan titik awal':'Tulis semua goresan, lalu tekan Periksa');
  actions(); ladder();
}
function refreshGuides(){ W.cells.forEach((c,ci)=>{ drawGuide(c,ci); c.el.classList.toggle('dim',W.lvl<=3&&W.cells.length>1&&ci!==W.cellIdx&&!W.done); }); }
function drawGuide(c,ci){
  const P=KVG[c.ch],L=W.lvl,cur=ci===W.cellIdx;
  let h=`<g stroke="#d9cfbf" stroke-width=".7" stroke-dasharray="2.5 2.5"><line x1="54.5" y1="0" x2="54.5" y2="109"/><line x1="0" y1="54.5" x2="109" y2="54.5"/></g>`;
  if(c.small) h+=`<rect x="20" y="28" width="72" height="72" fill="none" stroke="#b8ab97" stroke-width=".7" stroke-dasharray="1 2" rx="3"/><text x="21" y="25" font-size="5.5" fill="#7b7266" font-family="Instrument Sans">batas kana kecil</text>`;
  h+=`<defs><marker id="ar${ci}" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="3.6" markerHeight="3.6" orient="auto"><path d="M0,1L9,5L0,9" fill="none" stroke="#1f1b16" stroke-width="1.6"/></marker></defs>`;
  P.forEach(d=>{
    if(L===1) h+=`<path d="${d}" fill="none" stroke="#e9e2d5" stroke-width="7.5" stroke-linecap="round" stroke-linejoin="round"/>`;
    if(L===2) h+=`<path d="${d}" fill="none" stroke="#a89c89" stroke-width="2" stroke-linecap="round" stroke-dasharray="0.1 4.2"/>`;
  });
  if(L<=3&&!W.done) P.forEach((d,i)=>{
    if(c.acc.includes(i))return;
    const [x,y]=startOf(d), now=cur&&i===W.strokeIdx;
    if(L===1&&!now)return;
    h+=`<circle cx="${x}" cy="${y}" r="${now?2.8:2}" fill="${now?'#1f1b16':'#b8ab97'}"/>`;
    h+=`<text x="${x-6.5}" y="${y-3.5}" font-size="6.5" font-weight="600" font-family="Instrument Sans" fill="${now?'#1f1b16':'#a89c89'}">${i+1}</text>`;
    if(L===1&&now) h+=`<path d="${d}" fill="none" stroke="#1f1b16" stroke-opacity=".45" stroke-width="1.2" stroke-dasharray="2.5 2.5" marker-end="url(#ar${ci})"/>`;
  });
  c.g.innerHTML=h;
}
function setupCanvas(c){
  const fit=()=>{const r=c.el.getBoundingClientRect(); if(!r.width) return; const dpr=devicePixelRatio||1;c.cv.width=r.width*dpr;c.cv.height=r.height*dpr;c.ctx.setTransform(dpr*r.width/109,0,0,dpr*r.width/109,0,0);redraw(c);};
  fit(); requestAnimationFrame(fit); c.fit=fit;
  let cur=null;
  const pt=e=>{const r=c.cv.getBoundingClientRect();return[(e.clientX-r.left)*109/r.width,(e.clientY-r.top)*109/r.height];};
  c.cv.addEventListener('pointerdown',e=>{ if(W.done)return; if(W.lvl<=3&&W.cells.indexOf(c)!==W.cellIdx){verdict('','Selesaikan kotak yang aktif dulu');return;} e.preventDefault(); try{c.cv.setPointerCapture(e.pointerId);}catch(_){} cur=[pt(e)]; if(W.lvl<=3){ clearTimeout(c.t); c.mk.innerHTML=''; redraw(c); } });
  c.cv.addEventListener('pointermove',e=>{ if(!cur)return; cur.push(pt(e)); redraw(c,cur); });
  const end=()=>{ if(!cur)return; const s=cur; cur=null; if(s.length<3){redraw(c);return;} onStroke(c,s); };
  c.cv.addEventListener('pointerup',end); c.cv.addEventListener('pointercancel',()=>{cur=null;redraw(c);});
}
function ink(ctx,s,col,w=4){ ctx.strokeStyle=col;ctx.lineWidth=w;ctx.lineCap='round';ctx.lineJoin='round';ctx.beginPath();s.forEach((p,i)=>i?ctx.lineTo(...p):ctx.moveTo(...p));ctx.stroke(); }
function redraw(c,live,ghost){ c.ctx.clearRect(0,0,109,109); c.strokes.forEach(s=>ink(c.ctx,s.pts,s.bad?'#c8402a':'#1f1b16')); if(ghost)ink(c.ctx,ghost,'rgba(200,64,42,.85)'); if(live)ink(c.ctx,live,'#1f1b16'); }

/* ---------- penandaan pena merah ---------- */
let PLACED=[];
function tagAt(x,y,txt){ const w=txt.length*2.75+5; const tx=Math.min(Math.max(x-w/2,1),108-w); let ty=Math.min(Math.max(y-11,1),99);
  const hit=yy=>PLACED.some(p=>tx<p.x+p.w+1&&p.x<tx+w+1&&yy<p.y+9&&p.y<yy+9);
  for(let k=0;k<12&&hit(ty);k++) ty = ty+9>99 ? 1+k*9 : ty+9;
  PLACED.push({x:tx,y:ty,w}); return `<g class="tag"><rect x="${tx}" y="${ty}" width="${w}" height="8" rx="1.5" fill="#fffefa" stroke="#c8402a" stroke-width=".5"/><text x="${tx+2.5}" y="${ty+5.7}" font-size="5.2" font-family="Instrument Sans" fill="#c8402a">${esc(txt)}</text></g>`; }
const ARW=`<defs><marker id="xa" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="3.6" markerHeight="3.6" orient="auto"><path d="M0,1L9,5L0,9" fill="none" stroke="#1f1b16" stroke-width="1.6"/></marker></defs>`;
function expectedPath(d,n,withNum=true){ const [x,y]=startOf(d); return ARW+`<path class="expected" data-n="${n}" d="${d}" fill="none" stroke="#1f1b16" stroke-opacity=".6" stroke-width="1.4" stroke-dasharray="2 2" marker-end="url(#xa)"/>`+(withNum?`<circle cx="${x}" cy="${y}" r="2.2" fill="#1f1b16"/><text x="${x-6}" y="${y-3}" font-size="6" font-weight="600" font-family="Instrument Sans" fill="#1f1b16">${n}</text>`:''); }
function hanamaru(c){ c.mk.innerHTML=`<path class="hanamaru" d="M62,13 C88,14 101,36 98,58 C95,84 72,99 50,96 C26,93 11,74 13,52 C15,29 34,12 57,14 C70,15 80,21 87,29" fill="none" stroke="#c8402a" stroke-width="2.6" stroke-linecap="round" opacity=".9" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"><animate attributeName="stroke-dashoffset" from="1" to="0" dur=".6s" fill="freeze" calcMode="spline" keySplines=".22 1 .36 1" keyTimes="0;1"/></path>`; }

/* ---------- logika goresan ---------- */
function onStroke(c,s){
  const P=KVG[c.ch];
  if(W.lvl>=4){ c.strokes.push({pts:s}); redraw(c); if(!W.recorded) verdict('',`${W.cells.reduce((n,x)=>n+x.strokes.length,0)} goresan ditulis. Tekan Periksa bila selesai`); return; }
  const tol=TOL[W.lvl]*settings.tol, exp=W.strokeIdx, r=cmp(s,P[exp]);
  if(r.fwd<tol&&r.fwd<=r.rev){
    c.strokes.push({pts:s}); c.acc.push(exp); W.strokeIdx++; redraw(c);
    if(W.strokeIdx>=P.length){
      if(W.cellIdx<W.cells.length-1){ W.cellIdx++;W.strokeIdx=0; verdict('ok','Kotak ini selesai, lanjut ke kotak berikutnya'); }
      else { refreshGuides(); return finishGuided(); }
    } else verdict('ok',`Goresan ${exp+1} benar, lanjut goresan ${exp+2}`);
    refreshGuides(); return;
  }
  // ditolak: tampilkan goresanmu (merah) + goresan yang seharusnya
  W.rejects++; let why;
  if(r.rev<tol&&r.rev<r.fwd) why=`arah terbalik, mulai dari titik bernomor ${exp+1}`;
  else { const o=P.findIndex((d,i)=>i!==exp&&!c.acc.includes(i)&&cmp(s,d).fwd<tol); why=o>=0?`urutan salah, itu goresan ${o+1}. Sekarang goresan ${exp+1}`:`bentuk menyimpang dari goresan ${exp+1}`; }
  const um=resample(s)[Math.floor(N/2)]; PLACED=[];
  c.mk.innerHTML=expectedPath(P[exp],exp+1)+tagAt(um[0],um[1],why.split(',')[0]);
  redraw(c,null,s); c.el.classList.remove('shake'); void c.el.offsetWidth; c.el.classList.add('shake');
  verdict('bad',`Goresan ${exp+1} ditolak: ${why}`,['<li><span>Garis merah = goresanmu, garis putus-putus = goresan yang seharusnya</span></li>']);
  clearTimeout(c.t); c.t=setTimeout(()=>{redraw(c);c.mk.innerHTML='';},2200);
}
function finishGuided(){
  const clean=W.rejects===0;
  W.done=true; W.cells.forEach(c=>hanamaru(c));
  record(clean, clean?'Semua goresan benar tanpa penolakan':`Selesai, ${W.rejects} goresan sempat ditolak`, []);
}
function checkFree(){
  const tol=TOL[W.lvl]*settings.tol, list=[]; let bad=0;
  W.cells.forEach((c,ci)=>{
    c.strokes.forEach(s=>s.bad=0); PLACED=[]; const P=KVG[c.ch], pre=W.cells.length>1?`Kotak ${ci+1} · `:'';
    // pasangan serakah berdasarkan jarak terdekat (arah dinilai sesudahnya)
    const pairs=[]; c.strokes.forEach((s,si)=>P.forEach((d,ti)=>{const r=cmp(s.pts,d);pairs.push({si,ti,dist:Math.min(r.fwd,r.rev),rev:r.rev<r.fwd});}));
    pairs.sort((a,b)=>a.dist-b.dist); const us=new Set(),ut=new Set(),m=[];
    pairs.forEach(p=>{ if(!us.has(p.si)&&!ut.has(p.ti)&&p.dist<tol*2.2){us.add(p.si);ut.add(p.ti);m.push(p);} });
    let mk='';
    P.forEach((d,ti)=>{
      const p=m.find(x=>x.ti===ti), n=ti+1;
      if(!p){ bad++; list.push({bad:1,tag:pre+'goresan '+n,txt:'belum ditulis'}); mk+=expectedPath(d,n)+tagAt(...midOf(d),n+' belum ditulis'); return; }
      const s=c.strokes[p.si];
      if(p.dist>=tol){ bad++; s.bad=1; list.push({bad:1,tag:pre+'goresan '+n,txt:'bentuk menyimpang'}); mk+=expectedPath(d,n)+tagAt(...resample(s.pts)[12],n+' menyimpang'); }
      else if(p.rev){ bad++; s.bad=1; list.push({bad:1,tag:pre+'goresan '+n,txt:'arah terbalik'}); mk+=expectedPath(d,n)+tagAt(...resample(s.pts)[12],n+' arah terbalik'); }
      else list.push({tag:pre+'goresan '+n,txt:'benar'});
    });
    c.strokes.forEach((s,si)=>{ if(!us.has(si)){ bad++; s.bad=1; list.push({bad:1,tag:pre+'tambahan',txt:'goresan yang tidak ada di huruf ini'}); mk+=tagAt(...resample(s.pts)[12],'lebih'); } });
    // kana kecil yang ditulis terlalu besar = menyimpang
    if(c.small&&c.strokes.length){ const xs=c.strokes.flatMap(s=>s.pts.map(p=>p[0])), ys=c.strokes.flatMap(s=>s.pts.map(p=>p[1]));
      const w=Math.max(...xs)-Math.min(...xs), h=Math.max(...ys)-Math.min(...ys);
      if(w>80||h>80||Math.min(...ys)<18){ bad++; c.strokes.forEach(s=>s.bad=1); list.push({bad:1,tag:pre+'ukuran',txt:'terlalu besar untuk kana kecil, tulis di dalam batas'}); mk+=tagAt(54,12,'terlalu besar'); } }
    redraw(c); c.mk.innerHTML=mk;
  });
  const ok=bad===0;
  if(ok) W.cells.forEach(hanamaru);
  if(W.lvl===5){ W.done=true;
    verdict(ok?'ok':'bad', ok?'Pemeriksaan otomatis: semua goresan cocok':'Pemeriksaan otomatis menemukan '+bad+' masalah', list.map(fmtLi), `Sekarang nilai sendiri: apakah tulisanmu terbaca sebagai <span lang="ja">${esc(W.word.writeKana)}</span>`);
    $('#wAct').innerHTML='<button class="btn" id="s1">Benar</button><button class="btn sec" id="s0">Salah</button>';
    $('#s1').onclick=()=>recordWord(true,list);
    $('#s0').onclick=()=>recordWord(false,list);
  } else if(W.recorded){
    if(ok) W.done=true;
    verdict(ok?'ok':'bad', ok?'Perbaikan benar, semua goresan cocok':`Masih ada ${bad} goresan yang perlu diperbaiki`, list.map(fmtLi), 'Perbaikan tidak mengubah tangga level. Yang dicatat adalah pemeriksaan pertama');
    fixActions(ok);
  } else {
    W.recorded=true; W.peekOk=W.peeked;
    record(ok&&!W.peeked, ok?(W.peeked?'Bentuk cocok, tapi contoh sempat diintip':'Bentuk cocok dengan contoh'):`Ada ${bad} goresan yang perlu diperbaiki`, list, ok);
    if(ok) W.done=true; else fixActions(false);
  }
}
const fmtLi=l=>`<li class="${l.bad?'bad':'ok'}"><span class="tag">${l.tag}</span><span>${l.txt}</span></li>`;
function record(clean,msg,list,shapeOk){
  const id=W.item,p=writeSt(id),off=p.guideLevel; let after=''; W.follow=W.lvl===off;
  if(W.lvl!==off) after=`Latihan di level ${W.lvl}. Level resmi ${id} tetap ${off}`;
  else {
    const nStroke=W.cells.reduce((n,c)=>n+KVG[c.ch].length,0);
    if(clean){ p.clean++;p.fail=0;p.hist.push(1); const st=srsAnswer('write',id,true);
      if(p.clean>=3&&off<5){p.guideLevel=off+1;p.clean=0;after=`Tiga kali bersih berturut-turut. ${id} naik ke level ${off+1}. SRS menulis: kotak ${st.box}`;}
      else after=`Bersih ${p.clean} dari 3 untuk naik level. SRS menulis: naik ke kotak ${st.box}`;
    } else { p.clean=0;p.hist.push(0);
      const heavy=(W.rejects>nStroke/2||W.lvl>=4||msg.startsWith('Menyerah'))&&!W.peekOk;
      if(heavy){ p.fail++; srsAnswer('write',id,false);
        if(p.fail>=2&&off>1){p.guideLevel=off-1;p.fail=0;after=`Dua kali gagal berturut-turut. ${id} turun ke level ${off-1}. SRS menulis: kembali ke kotak 0`;}
        else after=`Gagal ${p.fail} dari 2 sebelum turun level. SRS menulis: kembali ke kotak 0`;}
      else after=W.peekOk?'Contoh sempat diintip, jadi tidak dihitung bersih dan tidak dihitung gagal. Hitungan bersih mulai lagi dari nol':'Hitungan bersih diulang dari nol. Penolakan masih di bawah separuh goresan, jadi belum dihitung gagal';
    }
    p.hist=p.hist.slice(-24); saveTrack('write');
  }
  verdict(clean||(W.peekOk&&shapeOk)?'ok':'bad',msg,list.map(fmtLi),after);
  nextActions(); ladder(); fillItemSelect(); Sync.soon();
  $$('#wLv button').forEach(b=>b.classList.toggle('official',+b.dataset.l===writeSt(id).guideLevel));
}
function recordWord(ok,list){
  const v=W.word, st=srsAnswer('wword',v.id,ok); st.hist=(st.hist||[]).concat(ok?1:0).slice(-24); saveTrack('wword'); Sync.soon();
  if(ok&&!W.cells.some(c=>c.mk.querySelector('.hanamaru'))) W.cells.forEach(hanamaru);
  verdict(ok?'ok':'bad',ok?'Dinilai sendiri: benar':'Dinilai sendiri: salah',list.map(fmtLi),`Dicatat untuk kata ${jp(v.writeKana)}. SRS menulis kata: kotak ${st.box}, ${dueText(st)}`);
  $('#wAct').innerHTML='<button class="btn" id="wNextW">Kata berikutnya</button><button class="btn sec" id="wSame">Tulis lagi</button>';
  $('#wNextW').onclick=()=>{W.word=pickWord(W.item);renderWrite();}; $('#wSame').onclick=renderWrite; ladder();
}
function nextActions(){
  $('#wAct').innerHTML='<button class="btn" id="wNext">Tulis lagi</button><button class="btn sec" id="wNextIt">Item berikutnya</button>';
  $('#wNext').onclick=()=>{ if(W.follow) W.lvl=official(W.item); renderWrite(); }; $('#wNextIt').onclick=()=>$('#wNextItem').click();
}
function fixActions(ok){
  if(ok){ nextActions(); return; }
  $('#wAct').innerHTML='<button class="btn" id="wFix">Hapus goresan merah</button><button class="btn sec" id="wRe">Periksa lagi</button><button class="btn sec" id="wRestart">Mulai dari awal</button>';
  $('#wFix').onclick=()=>{ W.cells.forEach(c=>{c.strokes=c.strokes.filter(s=>!s.bad);redraw(c);}); verdict('','Goresan merah dihapus. Tulis ulang bagian yang salah, lalu periksa lagi'); };
  $('#wRe').onclick=checkFree; $('#wRestart').onclick=renderWrite;
}
function verdict(kind,head,items=[],after=''){
  const mk=kind==='ok'?'<span class="mk" lang="ja">○</span>':kind==='bad'?'<span class="mk">×</span>':'';
  $('#wV').innerHTML=`<div class="head">${mk}<span>${head}</span></div>${items.length?`<ul>${items.join('')}</ul>`:''}${after?`<p class="after">${after}</p>`:''}`;
}
function actions(){
  $('#wAct').innerHTML=(W.lvl>=4?'<button class="btn" id="wCheck">Periksa</button>':'')+'<button class="btn sec" id="wGive">Menyerah</button>';
  if($('#wCheck')) $('#wCheck').onclick=checkFree;
  $('#wGive').onclick=()=>{ W.done=true; W.cells.forEach(c=>c.mk.innerHTML=KVG[c.ch].map((d,i)=>expectedPath(d,i+1)).join(''));
    if(W.lvl===5){ W.recorded=true; recordWord(false,[]); verdict('bad','Menyerah. Garis putus-putus menunjukkan bentuk yang benar',[],`Dicatat salah untuk kata ${jp(W.word.writeKana)}`); return; }
    W.recorded=true; record(false,'Menyerah, dihitung gagal. Garis putus-putus menunjukkan bentuk yang benar',[]); };
}
function ladder(){
  const p=writeSt(W.item);
  $('#wLadder').innerHTML=`<div class="row"><span>Item</span><b lang="ja">${W.item}</b></div><div class="row"><span>Level resmi</span><b class="num">${p.guideLevel} dari 5</b></div>
  <div class="row"><span>Bersih berturut-turut</span><b class="num">${p.clean} dari 3</b></div>
  <div class="row"><span>Gagal berturut-turut</span><b class="num">${p.fail} dari 2</b></div>
  <div class="row"><span>Kotak SRS menulis</span><b class="num">${p.box} dari 5</b></div>
  <div class="marks" aria-label="Riwayat">${p.hist.slice(-12).map(h=>h?'<span lang="ja">○</span>':'<span class="x">×</span>').join('')}</div>`;
}
$('#wUndo').onclick=()=>{ if(W.done||!W.cells.length)return; const c=W.cells[W.cellIdx];
  if(W.lvl<=3){ if(c.acc.length){c.acc.pop();c.strokes.pop();W.strokeIdx--;} else if(W.cellIdx>0){ W.cellIdx--; const pc=W.cells[W.cellIdx]; pc.acc.pop(); pc.strokes.pop(); W.strokeIdx=pc.acc.length; } }
  else { const cc=[...W.cells].reverse().find(x=>x.strokes.length); cc&&cc.strokes.pop(); }
  W.cells.forEach(x=>{if(!W.recorded)x.mk.innerHTML='';redraw(x);}); refreshGuides(); };
$('#wClear').onclick=()=>renderWrite();
$('#wAnim').onclick=()=>{ const c=W.cells[W.cellIdx]; if(!c) return; const P=KVG[c.ch],d=P[Math.min(W.strokeIdx,P.length-1)];
  const p=document.createElementNS(NS,'path'); p.setAttribute('d',d); p.setAttribute('fill','none'); p.setAttribute('stroke','#1f1b16'); p.setAttribute('stroke-width','4'); p.setAttribute('stroke-linecap','round');
  c.g.appendChild(p); const L=p.getTotalLength(); p.style.strokeDasharray=L;
  p.animate([{strokeDashoffset:L},{strokeDashoffset:0}],{duration:900,easing:'cubic-bezier(.22,1,.36,1)',fill:'forwards'}).onfinish=()=>setTimeout(()=>p.remove(),400); };
addEventListener('resize',()=>W.cells.forEach(c=>c.fit&&c.fit()));

SCREENS.write=(o)=>{
  closePick();
  if(o.item&&!writeIds().includes(o.item)){ const k=KANA_BY[o.item], s=structuredClone(kset('writeSet')); s.script=k.script; if(!s.groups.includes(k.group)) s.groups.push(k.group); setKset('writeSet',s); }
  kanaPicker($('#wSet'),{khusus:true,key:'writeSet'},()=>{ W.item=nextId('write',writeIds()); W.lvl=official(W.item); W.word=null; fillItemSelect(); renderWrite(); });
  if(o.fresh||!W.item||!writeIds().includes(W.item)){ W.item=nextId('write',writeIds()); W.lvl=official(W.item); }
  if(o.item){ W.item=o.item; W.lvl=official(W.item); }
  if(o.word){ W.lvl=5; }
  W.word=null; fillItemSelect(); renderWrite();
};
