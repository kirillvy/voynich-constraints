"""Карта словаря: уникальные слова и мостики по разделам.

Строит интерактивную HTML-карту: восемь разделов по кругу, приватные слова —
точки внутри сектора, слова из двух разделов — на хорде между ними,
слова из 3+ разделов — «облака» в центре. Любая точка кликабельна.

Запуск: ./run -m scripts.tools.word_map ru|en
"""
import collections
import json
import pathlib
import sys

from scripts import REPO
from scripts.lib.out import corpus as C

ORDER = ["herbal", "pharmaceutical", "astronomical", "zodiac",
         "cosmological", "biological", "stars", "text_only"]

TEXTS = {
    "ru": {
        "title": "Карта словаря Войнича",
        "h1": "Карта словаря",
        "hint": "клик — слово; колесо — зум; перетаскивание — поворот и наклон; Shift+перетаскивание — сдвиг; двойной клик — сброс",
        "placeholder": "слово или часть слова",
        "total": "всего слов",
        "private": "приватных (1 раздел)",
        "bridges": "мостиков (2)",
        "clouds": "облаков (3+)",
        "uniq": "своих", "shared": "общих",
        "sections": "разделов:",
        "names": {"herbal": "травник", "pharmaceutical": "фармацевтика",
                  "astronomical": "астрономия", "zodiac": "зодиак",
                  "cosmological": "космология", "biological": "биология",
                  "stars": "звёзды", "text_only": "текст"},
        "lang": "en", "lang_label": "English", "generator": "генератор слов →",
    },
    "en": {
        "title": "Voynich vocabulary map",
        "h1": "Vocabulary map",
        "hint": "click a dot; wheel — zoom; drag — rotate and tilt; Shift+drag — pan; double-click — reset",
        "placeholder": "word or part of a word",
        "total": "words in total",
        "private": "private (1 section)",
        "bridges": "bridges (2)",
        "clouds": "clouds (3+)",
        "uniq": "own", "shared": "shared",
        "sections": "sections:",
        "names": {"herbal": "herbal", "pharmaceutical": "pharmaceutical",
                  "astronomical": "astronomy", "zodiac": "zodiac",
                  "cosmological": "cosmology", "biological": "biological",
                  "stars": "stars", "text_only": "text"},
        "lang": "ru", "lang_label": "Русский", "generator": "word generator →",
    },
}


def main():
    lang = sys.argv[1] if len(sys.argv) > 1 else "en"
    lang = "en" if lang == "en" else "ru"
    freq = collections.Counter()
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        sec = r.get("section") or "?"
        for s in (r.get("text_clean") or "").split("."):
            w = "".join(c for c in s.lower() if "a" <= c <= "z")
            if len(w) >= 2:
                freq[(w, sec)] += 1
    words = collections.defaultdict(dict)
    for (w, sec), n in freq.items():
        words[w][sec] = n
    data = [[w, [[s, n] for s, n in sorted(d.items())]]
            for w, d in sorted(words.items())]
    js = {"sections": ORDER, "words": data}
    (pathlib.Path(REPO) / "results" / "structure" / "figures" / "word_map.json").write_text(
        json.dumps(js, ensure_ascii=False), encoding="utf-8")
    page = (TEMPLATE
            .replace("__TEXTS__", json.dumps(TEXTS, ensure_ascii=False))
            .replace("__LANG__", lang))
    out = pathlib.Path(REPO) / "results" / "structure" / "figures" / "word_map.html"
    out.write_text(page, encoding="utf-8")
    print(out)


TEMPLATE = """<!doctype html>
<html lang="__LANG__"><meta charset="utf-8">
<title></title>
<style>
html,body{height:100%;margin:0;overflow:hidden}
body{font:13px/1.35 Georgia,serif;background:#f4efe2;color:#3a2a12}
#wrap{display:flex;height:100vh}
#c{flex:1;position:relative;overflow:hidden;cursor:grab;display:flex;align-items:center;justify-content:center}
#c:active{cursor:grabbing}
canvas{width:100%;height:auto;aspect-ratio:14/9;display:block}
#side{width:300px;border-left:2px solid #8a6a3a;padding:10px;overflow:auto;background:#fbf6ea}
h1{font-size:15px;margin:6px 0}
small{color:#6b5433}
input{width:100%;padding:4px;margin:4px 0;font:12px monospace}
a.togen{display:inline-block;margin:6px 0 2px;padding:4px 9px;border:1px solid #8a6a3a;border-radius:12px;font-size:12px;color:#5a4426;text-decoration:none}
a.togen:hover{background:#f0e6d0}
.sw{float:right;display:flex;gap:4px;margin:2px 0 6px}
.sw button{font:12px/1 Georgia,serif;padding:5px 10px;border:1px solid #8a6a3a;border-radius:12px;background:#fff;color:#5a4426;cursor:pointer}
.sw button.on{background:#8a6a3a;color:#fff;border-color:#8a6a3a}
.dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:5px}
</style>
<div id="wrap">
 <div id="c"><canvas id="cv"></canvas></div>
 <div id="side">
  <div class="sw"><button type="button" id="bru">RU</button><button type="button" id="ben">EN</button></div>
  <a class="togen" id="togen" href="demos/generator/"></a>
  <h1 id="h1"></h1>
  <small id="hint"></small>
  <input id="q" placeholder="__PLACEHOLDER__">
  <div id="card"></div>
  <div id="legend"></div>
 </div>
</div>
<script>
const TEXTS = __TEXTS__;
let LANG = new URLSearchParams(location.search).get('lang') || "__LANG__";
let L = TEXTS[LANG];
let SECTIONS = [], DATA = [];
const c = document.getElementById('cv'), ctx = c.getContext('2d');
let W = 1400, H = 900, pts = [], hover = null, query = '';
let view = {a:0, p:0.30, s:1, x:0, y:0};
let SEC = {}, COL = {};
function buildIndex(){
  SEC = {}; SECTIONS.forEach(s=>SEC[s]={u:0,sh:0,tot:0});
  for (const d of DATA) for (const a of d[1]){
    const st = SEC[a[0]]; if (!st) continue;
    st.tot++;
    if (d[1].length === 1) st.u++; else st.sh++;
  }
  COL = {};
  SECTIONS.forEach((s,i)=>{ COL[s] = 'hsl('+(i*45%360)+',55%,42%)'; });
}
const cloudCol = n=>'hsl('+(n*40%360)+',40%,55%)';

function resize(){
  c.width = W*devicePixelRatio; c.height = H*devicePixelRatio;

  layout();
}

let nodes = {};
function layout(){
  const cx = W/2, cy = H/2, R = Math.min(W,H)*0.30;
  nodes = {};
  SECTIONS.forEach((s,i)=>{
    const a = -Math.PI/2 + i*2*Math.PI/SECTIONS.length;
    nodes[s] = {x: cx+R*Math.cos(a), y: cy+R*Math.sin(a), a};
  });
  pts = [];
  const bySec = {}, byPair = {}, clouds = {3:[],4:[],5:[],6:[],7:[],8:[]};
  SECTIONS.forEach(s=>bySec[s]=[]);
  for (const [w, arr] of DATA){
    const secs = arr.map(a=>a[0]);
    if (secs.length === 1) bySec[secs[0]].push([w, arr]);
    else if (secs.length === 2) {
      const k = secs.slice().sort().join('|');
      (byPair[k] = byPair[k] || []).push([w, arr]);
    } else clouds[secs.length].push([w, arr]);
  }
  SECTIONS.forEach((s)=>{
    const list = bySec[s], n0 = nodes[s];
    const a = n0.a, half = Math.PI/SECTIONS.length*0.92;
    const r0 = 70, r1 = Math.min(W,H)*0.32;
    const perRing = Math.max(8, Math.floor((r1-r0)/6));
    const rings = Math.max(1, Math.ceil(list.length/perRing));
    const step = rings>1 ? (r1-r0)/(rings-1) : 1;
    list.forEach((it, j)=>{
      const ring = Math.floor(j/perRing), k = j%perRing;
      const rr = r0 + ring*step, t = perRing<=1?0.5:k/(perRing-1);
      const aa = a - half + 2*half*t;
      pts.push({x: W/2+rr*Math.cos(aa), y: H/2+rr*Math.sin(aa), z: 0,
                w: it[0], arr: it[1], kind:'p', sec:s, color:COL[s], r:2.2});
    });
  });
  // bridges: on chords, floating above the plane
  for (const k in byPair){
    const [a,b] = k.split('|'), A = nodes[a], B = nodes[b], list = byPair[k];
    const dx = B.x-A.x, dy = B.y-A.y, len = Math.hypot(dx,dy);
    const nx = -dy/len, ny = dx/len;
    list.forEach((it,j)=>{
      const t = 0.18 + 0.64*((j*0.618)%1);
      const off = ((j%15)-7)*1.6;
      pts.push({x: A.x+dx*t+nx*off, y: A.y+dy*t+ny*off, z: 16,
                w: it[0], arr: it[1], kind:'b', color:'#a8601a', r:2.0});
    });
  }
  // clouds: above their home field, highest layer
  const cloudBySec = {};
  SECTIONS.forEach(s=>cloudBySec[s]=[]);
  for (const n of [3,4,5,6,7,8]) for (const it of clouds[n]) {
    let home = it[1][0][0], best = 0;
    for (const a of it[1]) if (a[1] > best){ best = a[1]; home = a[0]; }
    cloudBySec[home].push({it, n});
  }
  SECTIONS.forEach((s)=>{
    const list = cloudBySec[s];
    if (!list.length) return;
    const a = nodes[s].a, half = Math.PI/SECTIONS.length*0.9;
    const rr0 = Math.min(W,H)*0.32 - 88;
    list.forEach((c, j)=>{
      const t = list.length === 1 ? 0.5 : 0.06 + 0.88*j/(list.length-1);
      const rr = rr0 + 26*(j%3);
      const aa = a - half + 2*half*t;
      pts.push({x: W/2+rr*Math.cos(aa), y: H/2+rr*Math.sin(aa),
                z: 120 + (c.n-3)*26,
                w: c.it[0], arr: c.it[1], kind:'c'+c.n, color:cloudCol(c.n),
                r: c.n===8?4.2:c.n===7?3.5:2.8});
    });
  });
  draw();
}

function project(p){
  const cx = W/2, cy = H/2;
  const dx = p.x-cx, dy = p.y-cy;
  const ca = Math.cos(view.a), sa = Math.sin(view.a);
  const x1 = dx*ca - dy*sa, y1 = dx*sa + dy*ca;
  const cp = Math.cos(view.p), sp = Math.sin(view.p);
  const y2 = y1*cp - p.z*sp;
  const d  = -(y1*sp + p.z*cp);
  const k = 1;
  return {sx: cx + view.x + x1*k*view.s, sy: cy + view.y + y2*k*view.s, d};
}

function draw(){
  if (!DATA.length) return;
  ctx.setTransform(1,0,0,1,0,0);
  ctx.clearRect(0,0,c.width,c.height);
  ctx.setTransform(devicePixelRatio,0,0,devicePixelRatio,0,0);
  ctx.font = '13px Georgia';

  // chord lines between sections (at bridge height)
  const cnt = {};
  for (const p of pts) if (p.kind==='b'){
    const k = p.arr.map(a=>a[0]).sort().join('|'); cnt[k]=(cnt[k]||0)+1;
  }
  for (const k in cnt){
    const [a,b]=k.split('|'), A = project({x:nodes[a].x,y:nodes[a].y,z:26}),
          B = project({x:nodes[b].x,y:nodes[b].y,z:26});
    ctx.beginPath(); ctx.moveTo(A.sx,A.sy); ctx.lineTo(B.sx,B.sy);
    ctx.strokeStyle='rgba(168,96,26,0.12)';
    ctx.lineWidth=Math.max(1, Math.min(9, cnt[k]/70)); ctx.stroke();
  }

  const order = pts.map(p=>({p, q:project(p), cloud: p.kind[0]==='c'}))
    .sort((a,b)=> b.q.d - a.q.d);
  for (const o of order){
    const p = o.p, q = o.q;
    p.px = q.sx; p.py = q.sy;
    if (query && !p.w.includes(query)) continue;
    ctx.beginPath(); ctx.arc(q.sx, q.sy, p.r, 0, 7);
    ctx.fillStyle = p.color; ctx.fill();
    if (p.kind[0]==='c'){
      ctx.lineWidth = 1.2; ctx.strokeStyle = 'rgba(244,239,226,0.9)'; ctx.stroke();
    }
    if (hover === p){ ctx.strokeStyle='#000'; ctx.lineWidth=1.6; ctx.stroke(); }
  }

  SECTIONS.forEach((s)=>{
    const n = nodes[s], rl = Math.min(W,H)*0.42;
    const q = project({x: W/2 + rl*Math.cos(n.a), y: H/2 + rl*Math.sin(n.a), z: 0});
    ctx.textAlign='center'; ctx.lineWidth=3; ctx.strokeStyle='#f4efe2';
    ctx.strokeText(L.names[s], q.sx, q.sy); ctx.fillStyle = COL[s];
    ctx.fillText(L.names[s], q.sx, q.sy);
    ctx.font = '11px Georgia';
    const num = `(${SEC[s].u} / ${SEC[s].sh})`;
    ctx.strokeText(num, q.sx, q.sy+14); ctx.fillStyle = '#6b5433';
    ctx.fillText(num, q.sx, q.sy+14);
    ctx.font = '13px Georgia';
  });
}

function pick(mx,my){
  let best=null, bd=100;
  for (const p of pts){
    if (p.px === undefined) continue;
    const d = (p.px-mx)**2 + (p.py-my)**2;
    if (d < bd){ bd = d; best = p; }
  }
  return best;
}

let drag = null, moved = 0;
c.addEventListener('mousedown', e=>{ drag = {x:e.clientX, y:e.clientY, a:view.a, p:view.p, vx:view.x, vy:view.y}; moved = 0; });
window.addEventListener('mouseup', ()=>{ drag = null; });
c.addEventListener('mousemove', e=>{
  const r = c.getBoundingClientRect();
  if (drag){
    const dx = e.clientX-drag.x, dy = e.clientY-drag.y;
    if (Math.abs(dx)+Math.abs(dy) > 2){
      moved = 1;
      if (e.shiftKey){ view.x = drag.vx+dx; view.y = drag.vy+dy; }
      else {
        view.a = drag.a + dx*0.006;
        view.p = Math.max(0.05, Math.min(88*Math.PI/180, drag.p + dy*0.010)); // наклон почти до горизонта
      }
      draw();
    }
    return;
  }
  const p = pick(e.clientX-r.left, e.clientY-r.top);
  if (p!==hover){ hover=p; draw(); }
  c.title = p ? p.w : '';
});
c.addEventListener('wheel', e=>{
  e.preventDefault();
  const k = Math.exp(-e.deltaY*0.0012);
  view.s = Math.min(8, Math.max(0.5, view.s*k));
  draw();
}, {passive:false});
c.addEventListener('dblclick', ()=>{ view = {a:0, p:0.30, s:1, x:0, y:0}; draw(); });
c.addEventListener('click', e=>{
  if (moved) return;
  const r = c.getBoundingClientRect();
  const p = pick(e.clientX-r.left, e.clientY-r.top);
  if (!p) return;
  const arr = p.arr.map(a=>`${L.names[a[0]]}: ${a[1]}`).join('<br>');
  document.getElementById('card').innerHTML =
    `<b>${p.w}</b><br>${L.sections} ${p.arr.length}<br>${arr}`;
});
document.getElementById('q').addEventListener('input', e=>{
  query = e.target.value.trim().toLowerCase(); draw();
});
function applyLang(){
  document.documentElement.lang = LANG;
  document.title = L.title;
  document.getElementById('h1').textContent = L.h1;
  document.getElementById('hint').textContent = L.hint;
  document.getElementById('q').placeholder = L.placeholder;
  document.getElementById('bru').classList.toggle('on', LANG === 'ru');
  document.getElementById('ben').classList.toggle('on', LANG === 'en');
  const tg = document.getElementById('togen'); tg.textContent = L.generator; tg.href = 'demos/generator/' + (LANG === 'ru' ? '?lang=ru' : '?lang=en');
  const setLang = (v)=>{
    LANG = v;
    const u = new URL(location); u.searchParams.set('lang', LANG); history.replaceState(null,'',u);
    L = TEXTS[LANG]; applyLang(); if (DATA.length) { finish(); draw(); }
  };
  document.getElementById('bru').onclick = ()=>setLang('ru');
  document.getElementById('ben').onclick = ()=>setLang('en');
  if (DATA.length) { finish(); draw(); }
}

function finish(){
  const n1=DATA.filter(d=>d[1].length===1).length,
        n2=DATA.filter(d=>d[1].length===2).length,
        n3=DATA.filter(d=>d[1].length>=3).length;
  let rows = '';
  for (const s of SECTIONS){
    rows += `<tr><td><span class="dot" style="background:${COL[s]}"></span>${L.names[s]}</td>`+
            `<td align="right">${SEC[s].u}</td><td align="right">${SEC[s].sh}</td></tr>`;
  }
  document.getElementById('legend').innerHTML =
    `<hr><b>${L.total}: ${DATA.length}</b><br>${L.private}: ${n1}<br>`+
    `${L.bridges}: ${n2}<br>${L.clouds}: ${n3}`+
    `<hr><table style="width:100%;border-collapse:collapse;font-size:12px">`+
    `<tr><th align="left"></th><th align="right">${L.uniq}</th><th align="right">${L.shared}</th></tr>`+
    rows + `</table>`;
  resize();
}
fetch('word_map.json').then(r=>r.json()).then(d=>{
  SECTIONS = d.sections; DATA = d.words;
  buildIndex(); applyLang();
}).catch(err=>{
  document.getElementById('card').innerHTML =
    '<p style="color:#a33">Не удалось прочитать <code>word_map.json</code>.<br>' +
    'Запустите из корня репозитория:<br><code>./run -m http.server</code><br>' +
    'и откройте <code>http://127.0.0.1:8000/results/structure/figures/word_map.html</code>.</p>';
  console.error(err);
});
</script></html>
"""


if __name__ == "__main__":
    main()
