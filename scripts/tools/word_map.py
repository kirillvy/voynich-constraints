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
        "hint": "точка — слово; клик — подробности; колесо — зум; перетаскивание — сдвиг; Shift+перетаскивание — поворот",
        "placeholder": "слово или часть слова",
        "total": "всего слов",
        "private": "приватных (1 раздел)",
        "bridges": "мостиков (2)",
        "clouds": "облаков (3+)",
        "sections": "разделов:",
        "names": {"herbal": "травник", "pharmaceutical": "фармацевтика",
                  "astronomical": "астрономия", "zodiac": "зодиак",
                  "cosmological": "космология", "biological": "биология",
                  "stars": "звёзды", "text_only": "текст"},
        "lang": "en", "lang_label": "English",
    },
    "en": {
        "title": "Voynich vocabulary map",
        "h1": "Vocabulary map",
        "hint": "a dot is a word; click for details; wheel — zoom; drag — pan; Shift+drag — rotate",
        "placeholder": "word or part of a word",
        "total": "words in total",
        "private": "private (1 section)",
        "bridges": "bridges (2)",
        "clouds": "clouds (3+)",
        "sections": "sections:",
        "names": {"herbal": "herbal", "pharmaceutical": "pharmaceutical",
                  "astronomical": "astronomy", "zodiac": "zodiac",
                  "cosmological": "cosmology", "biological": "biological",
                  "stars": "stars", "text_only": "text"},
        "lang": "ru", "lang_label": "Русский",
    },
}


def main():
    lang = sys.argv[1] if len(sys.argv) > 1 else "ru"
    T = TEXTS[lang]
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
    page = (TEMPLATE
            .replace("__DATA__", json.dumps(data, ensure_ascii=False))
            .replace("__SECTIONS__", json.dumps(ORDER))
            .replace("__T__", json.dumps(T, ensure_ascii=False))
            .replace("__TITLE__", T["title"])
            .replace("__H1__", T["h1"])
            .replace("__HINT__", T["hint"])
            .replace("__PLACEHOLDER__", T["placeholder"])
            .replace("__OTHER__", "word_map.html" if lang == "en" else "word_map.en.html")
            .replace("__OTHER_LABEL__", T["lang_label"])
            .replace("__LANG__", lang))
    suffix = "" if lang == "ru" else ".en"
    out = pathlib.Path(REPO) / "results" / "structure" / f"word_map{suffix}.html"
    out.write_text(page, encoding="utf-8")
    print(out)


TEMPLATE = """<!doctype html>
<html lang="__LANG__"><meta charset="utf-8">
<title>__TITLE__</title>
<style>
html,body{height:100%;margin:0;overflow:hidden}
body{font:13px/1.35 Georgia,serif;background:#f4efe2;color:#3a2a12}
#wrap{display:flex;height:100vh}
#c{flex:1;overflow:auto}
canvas{display:block}
#side{width:320px;border-left:2px solid #8a6a3a;padding:10px;overflow:auto;background:#fbf6ea}
h1{font-size:15px;margin:6px 0}
small{color:#6b5433}
input{width:100%;padding:4px;margin:4px 0;font:12px monospace}
a.lang{float:right;font-size:11px;color:#8a6a3a}
</style>
<div id="wrap">
 <div id="c"><canvas id="cv"></canvas></div>
 <div id="side">
  <a class="lang" href="__OTHER__">__OTHER_LABEL__</a>
  <h1>__H1__</h1>
  <small>__HINT__</small>
  <input id="q" placeholder="__PLACEHOLDER__">
  <div id="card"></div>
  <div id="legend"></div>
 </div>
</div>
<script>
const SECTIONS = __SECTIONS__, L = __T__;
const DATA = __DATA__;
const c = document.getElementById('cv'), ctx = c.getContext('2d');
let W = 1400, H = 900, pts = [], hover = null, query = '', view = {s:1, r:0, x:0, y:0};
const COL = {};
SECTIONS.forEach((s,i)=>{ COL[s] = 'hsl('+(i*45%360)+',55%,42%)'; });
const cloudCol = n=>'hsl('+(n*40%360)+',40%,55%)';
function resize(){
  c.width = W*devicePixelRatio; c.height = H*devicePixelRatio;
  c.style.width = W+'px'; c.style.height = H+'px';
  ctx.setTransform(devicePixelRatio,0,0,devicePixelRatio,0,0);
  layout(); draw();
}
let nodes = {};
function layout(){
  const cx = W/2, cy = H/2, R = Math.min(W,H)*0.32;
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
  SECTIONS.forEach((s,i)=>{
    const list = bySec[s], n0 = nodes[s];
    const a = n0.a, half = Math.PI/SECTIONS.length*0.92;
    const r0 = 70, r1 = Math.min(W,H)*0.33;
    const perRing = Math.max(8, Math.floor((r1-r0)/6));
    const rings = Math.max(1, Math.ceil(list.length/perRing));
    const step = rings>1 ? (r1-r0)/(rings-1) : 1;
    list.forEach((it, j)=>{
      const ring = Math.floor(j/perRing), k = j%perRing;
      const rr = r0 + ring*step, t = perRing<=1?0.5:k/(perRing-1);
      const aa = a - half + 2*half*t;
      pts.push({x: W/2+rr*Math.cos(aa), y: H/2+rr*Math.sin(aa), w: it[0], arr: it[1],
                kind:'p', sec:s, color:COL[s], r:2.1});
    });
  });
  for (const k in byPair){
    const [a,b] = k.split('|'), A = nodes[a], B = nodes[b], list = byPair[k];
    const dx = B.x-A.x, dy = B.y-A.y, len = Math.hypot(dx,dy);
    const nx = -dy/len, ny = dx/len;
    list.forEach((it,j)=>{
      const t = 0.18 + 0.64*((j*0.618)%1);
      const off = ((j%15)-7)*1.7;
      pts.push({x: A.x+dx*t+nx*off, y: A.y+dy*t+ny*off, w: it[0], arr: it[1],
                kind:'b', color:'#b06a20', r:1.9});
    });
  }
  // clouds: over the fields of their home section (outer arc), drawn last
  const cloudBySec = {};
  SECTIONS.forEach(s=>cloudBySec[s]=[]);
  for (const n of [3,4,5,6,7,8]) for (const it of clouds[n]) {
    let home = it[1][0][0];
    for (const a of it[1]) if (a[1] > (it[1].find(q=>q[0]===home)||{1:0})[1]) home = a[0];
    cloudBySec[home].push({it, n});
  }
  SECTIONS.forEach((s)=>{
    const list = cloudBySec[s];
    if (!list.length) return;
    const a = nodes[s].a, half = Math.PI/SECTIONS.length*0.9;
    const rr0 = Math.min(W,H)*0.33 + 14;
    list.forEach((c, j)=>{
      const t = list.length === 1 ? 0.5 : 0.06 + 0.88*j/(list.length-1);
      const rr = rr0 + 22*(j%3);
      const aa = a - half + 2*half*t;
      pts.push({x: W/2+rr*Math.cos(aa), y: H/2+rr*Math.sin(aa), w: c.it[0], arr: c.it[1],
                kind:'c'+c.n, color:cloudCol(c.n), r: c.n===8?4.6:c.n===7?3.8:3});
    });
  });
}
function draw(){
  ctx.setTransform(1,0,0,1,0,0);
  ctx.clearRect(0,0,c.width,c.height);
  ctx.setTransform(devicePixelRatio,0,0,devicePixelRatio,0,0);
  ctx.translate(view.x, view.y);
  ctx.translate(W/2, H/2);
  ctx.rotate(view.r);
  ctx.scale(view.s, view.s);
  ctx.translate(-W/2, -H/2);
  ctx.font = '13px Georgia';
  const cnt = {};
  for (const p of pts) if (p.kind==='b'){
    const k = p.arr.map(a=>a[0]).sort().join('|'); cnt[k]=(cnt[k]||0)+1;
  }
  for (const k in cnt){
    const [a,b]=k.split('|'), A=nodes[a], B=nodes[b];
    ctx.beginPath(); ctx.moveTo(A.x,A.y); ctx.lineTo(B.x,B.y);
    ctx.strokeStyle='rgba(176,106,32,0.10)';
    ctx.lineWidth=Math.max(1, Math.min(10, cnt[k]/60)); ctx.stroke();
  }
  const order = pts.slice().sort((a,b)=> (a.kind[0]==='c') - (b.kind[0]==='c'));
  for (const p of order){
    if (query && !p.w.includes(query)) continue;
    ctx.beginPath(); ctx.arc(p.x,p.y,p.r,0,7); ctx.fillStyle = p.color; ctx.fill();
    if (p.kind[0]==='c'){ ctx.lineWidth=1.2; ctx.strokeStyle='rgba(244,239,226,0.9)'; ctx.stroke(); }
    if (hover === p){ ctx.strokeStyle='#000'; ctx.lineWidth=1.5; ctx.stroke(); }
  }
  SECTIONS.forEach(s=>{
    const n = nodes[s], rl = Math.min(W,H)*0.44;
    const tx = W/2 + rl*Math.cos(n.a), ty = H/2 + rl*Math.sin(n.a);
    ctx.textAlign='center'; ctx.lineWidth=3; ctx.strokeStyle='#f4efe2';
    ctx.strokeText(L.names[s], tx, ty); ctx.fillStyle = COL[s];
    ctx.fillText(L.names[s], tx, ty);
  });
}
function toWorld(e){
  const r = c.getBoundingClientRect();
  const sx = (e.clientX-r.left) - view.x - W/2, sy = (e.clientY-r.top) - view.y - H/2;
  const cs = Math.cos(-view.r), sn = Math.sin(-view.r);
  return {x: (cs*sx - sn*sy)/view.s + W/2, y: (sn*sx + cs*sy)/view.s + H/2};
}
function pick(x,y){
  let best=null, bd=81/view.s;
  for (const p of pts){ const d=(p.x-x)**2+(p.y-y)**2; if(d<bd){bd=d;best=p;} }
  return best;
}
let drag = null, moved = 0;
c.addEventListener('mousedown', e=>{ drag = {x:e.clientX, y:e.clientY, vx:view.x, vy:view.y, vr:view.r}; moved = 0; });
window.addEventListener('mouseup', ()=>{ drag = null; });
c.addEventListener('mousemove', e=>{
  if (drag){
    const dx = e.clientX-drag.x, dy = e.clientY-drag.y;
    if (Math.abs(dx)+Math.abs(dy) > 2){
      moved = 1;
      if (e.shiftKey){ view.r = drag.vr + dx*0.006; }
      else { view.x = drag.vx+dx; view.y = drag.vy+dy; }
      draw();
    }
    return;
  }
  const w = toWorld(e), p = pick(w.x, w.y);
  if (p!==hover){ hover=p; draw(); }
  c.title = p ? p.w : '';
});
c.addEventListener('wheel', e=>{
  e.preventDefault();
  const r = c.getBoundingClientRect();
  const mx = e.clientX-r.left, my = e.clientY-r.top;
  const k = Math.exp(-e.deltaY*0.0012);
  const ns = Math.min(8, Math.max(0.5, view.s*k));
  const kk = ns/view.s;
  view.x = mx - (mx-view.x)*kk; view.y = my - (my-view.y)*kk; view.s = ns;
  draw();
}, {passive:false});
c.addEventListener('dblclick', ()=>{ view = {s:1,r:0,x:0,y:0}; draw(); });
c.addEventListener('click', e=>{
  if (moved) return;
  const w = toWorld(e), p = pick(w.x, w.y);
  if (!p) return;
  const arr = p.arr.map(a=>`${L.names[a[0]]}: ${a[1]}`).join('<br>');
  document.getElementById('card').innerHTML =
    `<b>${p.w}</b><br>${L.sections} ${p.arr.length}<br>${arr}`;
});
document.getElementById('q').addEventListener('input', e=>{
  query = e.target.value.trim().toLowerCase(); draw();
});
const n1=DATA.filter(d=>d[1].length===1).length,
      n2=DATA.filter(d=>d[1].length===2).length,
      n3=DATA.filter(d=>d[1].length>=3).length;
document.getElementById('legend').innerHTML =
  `<hr><b>${L.total}: ${DATA.length}</b><br>${L.private}: ${n1}<br>`+
  `${L.bridges}: ${n2}<br>${L.clouds}: ${n3}`;
resize();
</script></html>
"""

if __name__ == "__main__":
    main()
