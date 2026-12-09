
let CANON = {hapax:68.02, length:4.456, h2:2.503, succ:9.699, top10:34.23, within:1.503, boundary:0.174};
let BAND = {hapax:[67.4,72.4], length:[4.11,4.75], h2:[2.26,2.65], succ:[8.28,10.28], top10:[32.0,39.9], within:[1.4,1.72], boundary:[0.117,0.241]};
const GLYPH = [["cth","C"],["ckh","K"],["cfh","F"],["cph","P"],["ch","H"],["sh","S"]];
const glyph = w => GLYPH.reduce((s,[a,b])=>s.split(a).join(b), w);
let T=null, ROWS={}, PICKCACHE=new WeakMap(), LAST=[];
function buildRows(){ for(const [src,dst] of [[T.inner,'inner'],[T.bound,'bound']]){ const rows={}; for(const k in src){ const i=k.indexOf('|'); (rows[k.slice(0,i)] ||= {})[k.slice(i+1)]=src[k]; } ROWS[dst]=rows; } }
fetch('../tables.json').then(r=>r.json()).then(d=>{T=d; if(d.canon) CANON=Object.assign(CANON,d.canon); if(d.band) BAND=d.band; buildRows(); const q=new URLSearchParams(location.search); if(q.get('mode')) document.getElementById('mode').value=q.get('mode');
  for(const k of ['count','leak','chains','q','seed']) if(q.get(k)) document.getElementById(k).value=q.get(k); syncMode();
  const pr=new URLSearchParams(location.search).get('preset');
  if(pr){ const el=document.getElementById('p'+pr); if(el){ el.click(); return; } }
  run();});
function mulberry(seed){let a=seed>>>0;return function(){a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296;}}
function pick(counter, rng){
  let c=PICKCACHE.get(counter);
  if(!c){ const keys=Object.keys(counter); const cum=[]; let total=0; for(const k of keys){ total+=counter[k]; cum.push(total); } c={keys,cum,total}; PICKCACHE.set(counter,c); }
  let r=rng()*c.total, lo=0, hi=c.keys.length-1;
  while(lo<hi){ const mid=(lo+hi)>>1; if(c.cum[mid] < r) lo=mid+1; else hi=mid; }
  return c.keys[lo];
}
function rowOf(key, src){ return ROWS[src===T.bound?'bound':'inner'][key] || {}; }
const UNITS_DESC = () => T.units.slice().sort((a,b)=>b.length-a.length || (a<b?-1:1));
function decompose(w){
  const us=UNITS_DESC(); let s=w, out=[];
  while(s.length){ let hit=null; for(const u of us){ if(s.startsWith(u)){ hit=u; break; } } if(!hit) return null; out.push(hit); s=s.slice(hit.length); }
  return out;
}
function sampleMorph(){
  const count=+document.getElementById('count').value, leak=+document.getElementById('leak').value, q=+document.getElementById('q').value;
  const rng=mulberry(+document.getElementById('seed').value||1);
  const words=[]; let prev=null;
  for(let i=0;i<count;i++){
    let unit;
    if(prev===null || rng()<leak) unit=pick(T.first,rng);
    else { const t=rowOf(prev,T.bound); unit=Object.keys(t).length?pick(t,rng):pick(T.first,rng); }
    const pool=T.stems_by_unit[unit];
    if(!pool){ const w=pick(T.by_start[unit],rng)||unit; const parts=decompose(w); prev=parts?parts[parts.length-1]:unit; words.push(w); continue; }
    const stem=pick(pool,rng);
    let w;
    if(q>0 && rng()<q) w=stem+pick(T.tails,rng);
    else { const key=stem.slice(-2); w=stem+pick(T.end_by_key[key]||T.end_by_key[key[1]]||{y:1},rng); }
    const parts=decompose(w); prev=parts?parts[parts.length-1]:unit; words.push(w);
  }
  return words;
}
function sample(){
  const mode=document.getElementById('mode').value; if(mode==='morph') return sampleMorph();
  const count=+document.getElementById('count').value, leak=+document.getElementById('leak').value, chains=+document.getElementById('chains').value;
  const rng=mulberry(+document.getElementById('seed').value||1);
  const words=[]; let prev=null;
  for(let i=0;i<count;i++){
    let unit;
    if(prev===null || rng()<leak) unit=pick(T.first,rng);
    else { const t=rowOf(prev,T.bound); unit=Object.keys(t).length?pick(t,rng):pick(T.first,rng); }
    if(rng()>=chains && T.by_start[unit]){
      const w=pick(T.by_start[unit],rng); const parts=decompose(w);
      if(!parts){ prev=null; words.push(w); continue; }
      prev=parts[parts.length-1]; words.push(w); continue;
    }
    let size=pick(T.lens,rng); const parts=[unit];
    while(parts.length<size){ const t=rowOf(parts[parts.length-1],T.inner); if(!Object.keys(t).length) break; parts.push(pick(t,rng)); }
    prev=parts[parts.length-1]; words.push(parts.join(''));
  }
  return words;
}
function metrics(toks){
  const flat=toks.join(''); const n=toks.length;
  const cnt={}; for(const w of toks) cnt[w]=(cnt[w]||0)+1;
  const types=Object.keys(cnt).length, hap=Object.values(cnt).filter(c=>c===1).length;
  const pairs={}; for(let i=0;i<flat.length-1;i++){ const k=flat[i]+flat[i+1]; pairs[k]=(pairs[k]||0)+1; }
  const tot=Object.values(pairs).reduce((a,b)=>a+b,0);
  const den={}; for(let i=0;i<flat.length-1;i++) den[flat[i]]=(den[flat[i]]||0)+1;
  let h2=0; for(const k in pairs){ const c=pairs[k], p=c/tot; h2-=p*Math.log2(c/den[k[0]]); }
  const bigramTop=Object.entries(pairs).sort((a,b)=>b[1]-a[1]).slice(0,10).reduce((s,x)=>s+x[1],0)/tot*100;
  const b={}; for(let i=0;i+1<toks.length;i++){ const k=toks[i].slice(-1)+toks[i+1][0]; b[k]=(b[k]||0)+1; }
  const tb=Object.values(b).reduce((a,c)=>a+c,0);
  const ends={}; for(let i=0;i+1<toks.length;i++){ const x=toks[i].slice(-1); ends[x]=(ends[x]||0)+1; }
  let cond=0; for(const k in b){ cond-=(b[k]/tb)*Math.log2(b[k]/ends[k[0]]); }
  const wi={},wl={},wr={}; let wN=0;
  for(const w of toks){ for(let i=0;i<w.length-1;i++){ const k=w[i]+w[i+1]; wi[k]=(wi[k]||0)+1; wl[w[i]]=(wl[w[i]]||0)+1; wr[w[i+1]]=(wr[w[i+1]]||0)+1; wN++; } }
  let within=0; for(const k in wi){ const p=wi[k]/wN, pa=wl[k[0]]/wN, pb=wr[k[1]]/wN; within+=p*Math.log2(p/(pa*pb)); }
  const pairsB=toks.slice(0,-1).map((w,i)=>[w.slice(-1),toks[i+1][0]]);
  const bb={}; for(const [x,y] of pairsB){ bb[x+y]=(bb[x+y]||0)+1; }
  const tbB=pairsB.length; const mi=(cntMap)=>{ const l={},r={}; for(const k in cntMap){ l[k[0]]=(l[k[0]]||0)+cntMap[k]; r[k[1]]=(r[k[1]]||0)+cntMap[k]; } let s=0; for(const k in cntMap){ const c=cntMap[k]/tbB; s+=c*Math.log2(c/((l[k[0]]/tbB)*(r[k[1]]/tbB))); } return s; };
  let boundary=mi(bb)-0; let _raw=mi(bb), _null=0; window._dbg={raw:_raw};
  if(tbB>200){ const rng=mulberry(17); const right=toks.slice(1).map(w=>w[0]); const nulls=[];
    for(let s=0;s<6;s++){ for(let i=right.length-1;i>0;i--){ const j=Math.floor(rng()*(i+1)); [right[i],right[j]]=[right[j],right[i]]; }
      const cm={}; toks.slice(0,-1).forEach((w,i)=>{ const k=w.slice(-1)+right[i]; cm[k]=(cm[k]||0)+1; }); nulls.push(mi(cm)); }
    _null=nulls.reduce((a,b)=>a+b,0)/nulls.length; boundary-=_null; window._dbg={raw:_raw,null:_null}; }
  return {types, hapax:100*hap/types, length:flat.length/n, h2, succ:2**cond, top10:bigramTop, within, boundary};
}
function run(preset){
  if(preset){ const st=document.getElementById('status'); if(st) st.textContent='пресет: '+preset; }
  if(!T) return;
  try{
  const words=sample(); LAST=words;
  document.getElementById('sample').value=words.slice(0,120).join(' ')+(words.length>120?' …':'');
  const m=metrics(words.map(glyph));
  const rows=document.querySelector('#tbl tbody'); rows.innerHTML='';
  let hits=0;
  for(const k of ['hapax','length','h2','succ','top10','within','boundary']){
    const v = k==='boundary' ? Math.max(0,m[k]) : m[k];
    const [lo,hi]=BAND[k]; const ok=v>=lo&&v<=hi; if(ok) hits++;
    const tr=document.createElement('tr');
    tr.innerHTML=`<td>${L().m[k]}</td><td class="${ok?'ok':'bad'}">${k==='boundary'?Math.max(0,m[k]).toFixed(3):m[k].toFixed(2)}</td>
      <td>${CANON[k]}</td><td>${((( (k==='boundary'?Math.max(0,m[k]):m[k]) -CANON[k])/CANON[k])*100).toFixed(1)}%</td><td>${lo}–${hi}</td>`;
    rows.appendChild(tr);
  }
  document.getElementById('verdict').textContent=L().verdict(hits, words.length, m.types);
  document.getElementById('status').textContent=L().status(document.getElementById('seed').value, words.length) + (preset? ' · пресет: '+preset: '');
  }catch(e){ document.getElementById('verdict').textContent='ошибка: '+e.message; }
}
document.getElementById('run').onclick=()=>run();
document.getElementById('p5').onclick=e=>{e.preventDefault();document.getElementById('mode').value='chain';document.getElementById('leak').value=0.4;document.getElementById('chains').value=0.7;syncMode();run('нуль-модель');};
document.getElementById('p6').onclick=e=>{e.preventDefault();document.getElementById('mode').value='chain';document.getElementById('leak').value=0.9;document.getElementById('chains').value=0.5;syncMode();run('угол');};
document.getElementById('p7').onclick=e=>{e.preventDefault();
  document.getElementById('mode').value='morph'; document.getElementById('count').value=5000;
  document.getElementById('leak').value=0.15; document.getElementById('q').value=0.09;
  document.getElementById('seed').value=117; syncMode(); run('7/7');};
document.getElementById('p8').onclick=e=>{e.preventDefault();
  document.getElementById('mode').value='morph'; document.getElementById('count').value=30000;
  document.getElementById('leak').value=0.15; document.getElementById('q').value=0.09;
  document.getElementById('seed').value=117; syncMode(); run('30 000');};
document.getElementById('p9').onclick=e=>{e.preventDefault();
  document.getElementById('mode').value='chain'; document.getElementById('count').value=5000;
  document.getElementById('leak').value=0.2; document.getElementById('chains').value=0.5;
  document.getElementById('seed').value=173; syncMode(); run('7/7 chains');};
function syncMode(){ const morph=document.getElementById('mode').value==='morph';
  document.getElementById('q').disabled=!morph; document.getElementById('chains').disabled=morph;
  document.getElementById('q').parentElement.style.opacity=morph?1:0.45;
  document.getElementById('chains').parentElement.style.opacity=morph?0.45:1; }
document.getElementById('mode').onchange=syncMode;
document.getElementById('dl').onclick=()=>{
  const blob=new Blob([LAST.join(' ')+'\n'],{type:'text/plain;charset=utf-8'});
  const a=document.createElement('a'); a.href=URL.createObjectURL(blob);
  a.download=`voynich-${LAST.length}-words.txt`; a.click(); URL.revokeObjectURL(a.href);};
document.getElementById('again').onclick=()=>{const el=document.getElementById('seed'); el.value=(+el.value||1)+1; run();};

// ---- язык: одна страница, два набора строк ----
const I18N = {
  ru: {
    title: "Генератор на слогах: слово из таблиц",
    sub: "тот же механизм, что в репозитории; числа и канон считаются в браузере",
    howh: "Как работает генератор",
    how: "<p>Из инвентаря 70 слогов строятся таблицы: <b>начало слова</b> — по последним двум буквам предыдущего слова, <b>переходы</b> — между слогами внутри слова, <b>окончания</b> — по хвосту стема, и <b>длины</b> слов. Генерация — сэмплирование: первый слог из матрицы стыка (или заново, с вероятностью «с нуля»), середина по матрице переходов, конец из таблицы окончаний.</p><p>Режимы: <b>слоговые цепочки</b> — слово целиком из таблиц; <b>морфология</b> — стем + окончание. Правило хвостов добавляет редкие концовки, общие с рукописью. Числа считаются той же линейкой, что в репозитории (metrics.py), поэтому «5 из 7» — попадание в коридор, а не оценка похожести.</p><p>Честная версия — 6 из 7 на 30 000 слов; 7/7 получается на 5 000 слов подбором объёма и ручек: это демонстрация подгонки, а не языковая модель.</p>",
    tomap: "Карта словаря", mechh: "Механизм", mech: "механизм", mchain: "слоговые цепочки", mmorph: "морфология: стем+окончание",
    words: "слов", leak: "доля «с нуля» (start вместо стыка)", chains: "доля цепочек (остальное — настоящие слова)",
    seed: "seed", q: "правило хвостов q", run: "Сгенерировать", again: "Другой seed", dl: "Скачать текст",
    presets: "пресеты:", sample: "Сэмпл", nums: "Числа", measure: "мера", got: "получено", canon: "канон", delta: "Δ", corridor: "коридор",
    foot: "первый слог — из start или стыка, дальше по матрице, последний — из end-строки",
    m: {hapax:"гапакс", length:"длина", h2:"h2", succ:"продолжения", top10:"топ-10", within:"внутри", boundary:"стык"},
    verdict: (h,n,t) => `в коридоре ${h} из 7 · слов ${n} · типов ${t} (канон 7045)`,
    status: (s,n) => `seed ${s} · слов ${n} · нажми «Другой seed», чтобы получить другой текст`,
  },
  en: {
    title: "Syllable generator: a word from tables",
    sub: "the same mechanism as in the repository; numbers and canon are computed in the browser",
    howh: "How the generator works",
    how: "<p>Seven tables are built from the 70-syllable inventory: <b>word onset</b> from the last two letters of the previous word, <b>transitions</b> between syllables inside a word, <b>endings</b> from the stem tail, and <b>lengths</b>. Generation is sampling: the first syllable from the junction table (or from scratch), the middle from the transition table, the end from the ending table.</p><p>Modes: <b>syllable chains</b> (whole words from tables), <b>morphology</b> (stem + ending). The tail rule adds rare endings shared with the manuscript. Numbers use the same ruler as the repository (metrics.py), so \"5 of 7\" means the corridor, not similarity.</p><p>The honest version is 6 of 7 at 30,000 words; 7/7 appears at 5,000 words by choosing volume and knobs — a demonstration of overfitting, not a language model.</p>",
    tomap: "Vocabulary map", mechh: "Mechanism", mech: "mechanism", mchain: "syllable chains", mmorph: "morphology: stem+ending",
    words: "words", leak: "share 'from scratch' (start instead of junction)", chains: "share of chains (the rest are real words)",
    seed: "seed", q: "tail rule q", run: "Generate", again: "Another seed", dl: "Download text",
    presets: "presets:", sample: "Sample", nums: "Numbers", measure: "measure", got: "got", canon: "canon", delta: "Δ", corridor: "corridor",
    foot: "first syllable from start or junction, then the matrix, the last one from the end row",
    m: {hapax:"hapax", length:"length", h2:"h2", succ:"continuations", top10:"top-10", within:"within", boundary:"boundary"},
    verdict: (h,n,t) => `${h} of 7 inside the corridor · ${n} words · ${t} types (canon 7045)`,
    status: (s,n) => `seed ${s} · ${n} words · press "Another seed" for a different text`,
  },
};
let LANG = new URLSearchParams(location.search).get('lang') || 'ru';
const L = () => I18N[LANG];
function applyLang(){
  document.documentElement.lang = LANG;
  document.querySelectorAll('[data-i18n]').forEach(el => {
    const v = L()[el.dataset.i18n];
    if (typeof v === 'string') el.textContent = v;
  });
  document.querySelectorAll('[data-i18n-html]').forEach(el => {
    const v = L()[el.dataset.i18nHtml];
    if (typeof v === 'string') el.innerHTML = v;
  });
  document.getElementById('lang').textContent = LANG === 'ru' ? 'EN' : 'RU';
  const lng = document.getElementById('lang');
  const tmap = document.getElementById('tomap');
  if (tmap) tmap.href = LANG === 'ru' ? '../../?lang=ru' : '../../';
  document.getElementById('lang').onclick = () => {
    LANG = LANG === 'ru' ? 'en' : 'ru';
    const u = new URL(location); u.searchParams.set('lang', LANG); history.replaceState(null,'',u);
    applyLang(); run();
  };
  run();
}
applyLang();
