"""Ручная разметка глифов f57v: страница с кликами и автосохранением в TSV.

Ноутбук `06_f57v` поднимает локальный сервер, отдаёт страницу с картинкой и
складывает точки в `data/annotations/f57v_points.tsv` при каждом клике.
"""

from __future__ import annotations

import base64
import json
import pathlib
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from scripts import REPO

ROOT = pathlib.Path(REPO)
IMAGE = ROOT / "data" / "external" / "f57v" / "source.jpg"
POINTS = ROOT / "data" / "annotations" / "f57v_points.tsv"
HEADER = "ring\tglyph\tx\ty\tradius\tangle\n"


def _image_b64() -> str:
    """Картинка страницы как data URI для страницы разметки."""
    return base64.b64encode(IMAGE.read_bytes()).decode("ascii")


def _page() -> str:
    """HTML: картинка, кольца, клики, автосохранение."""
    return PAGE.replace("__IMAGE__", f"data:image/jpeg;base64,{_image_b64()}")


class Handler(BaseHTTPRequestHandler):
    """GET — страница и точки; POST — добавить/отменить точку."""

    def _send(self, body: bytes, kind: str = "text/html") -> None:
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        """Страница `/` или текущие точки `/points`."""
        if self.path.startswith("/points"):
            self._send(json.dumps(_rows(), ensure_ascii=False).encode(), "application/json")
            return
        self._send(_page().encode("utf-8"))

    def do_POST(self) -> None:
        """Добавить точку (`/points`) или убрать последнюю (`/undo`)."""
        length = int(self.headers.get("Content-Length", 0))
        if self.path.startswith("/clear"):
            POINTS.write_text(HEADER, encoding="utf-8")
        elif self.path.startswith("/undo"):
            _undo()
        else:
            point = json.loads(self.rfile.read(length) or b"{}")
            _append(point)
        self._send(b"{}", "application/json")

    def log_message(self, *_args: object) -> None:
        """Молчим: сервер локальный, шум в ноутбуке не нужен."""


def _rows() -> list[dict]:
    """Текущие точки из TSV."""
    if not POINTS.is_file():
        return []
    lines = POINTS.read_text(encoding="utf-8").splitlines()[1:]
    out = []
    for line in lines:
        cells = line.split("\t")
        if len(cells) < 6:
            continue
        out.append({"ring": cells[0], "glyph": cells[1], "x": float(cells[2]),
                    "y": float(cells[3]), "radius": float(cells[4]), "angle": float(cells[5])})
    return out


def _append(point: dict) -> None:
    """Дописать точку; заголовок создаётся при первой записи."""
    POINTS.parent.mkdir(parents=True, exist_ok=True)
    if not POINTS.is_file() or POINTS.stat().st_size == 0:
        POINTS.write_text(HEADER, encoding="utf-8")
    with POINTS.open("a", encoding="utf-8") as handle:
        handle.write("\t".join(str(point.get(k, "")) for k in
                               ("ring", "glyph", "x", "y", "radius", "angle")) + "\n")


def _undo() -> None:
    """Убрать последнюю точку."""
    if not POINTS.is_file():
        return
    lines = POINTS.read_text(encoding="utf-8").splitlines()
    if len(lines) > 1:
        POINTS.write_text("\n".join(lines[:-1]) + "\n", encoding="utf-8")


def start(port: int = 0) -> tuple[ThreadingHTTPServer, str]:
    """Поднять сервер в фоне; вернуть сервер и адрес страницы."""
    POINTS.parent.mkdir(parents=True, exist_ok=True)
    if not POINTS.is_file():
        POINTS.write_text(HEADER, encoding="utf-8")
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}/"


PAGE = r"""<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><title>f57v: разметка</title>
<style>
 body{font:14px system-ui;margin:0;background:#f5f5f7;color:#222}
 .wrap{display:grid;grid-template-columns:minmax(0,1fr) 240px;gap:12px;padding:12px}
 canvas{width:100%;height:auto;display:block;border:1px solid #444;background:#fff;cursor:crosshair}
 .panel{background:#fff;border:1px solid #ddd;border-radius:6px;padding:10px}
 button{width:100%;margin:4px 0;padding:6px;font:13px system-ui}
 .ring{display:flex;gap:6px;flex-wrap:wrap;margin:6px 0}
 label{font-size:13px}
 #st{font-size:12px;color:#555;margin-top:6px}
</style></head>
<body>
<div class="wrap">
  <div><canvas id="c"></canvas><div id="st"></div></div>
  <div class="panel">
    <div>кольцо:</div>
    <div class="ring">
      <label><input type="radio" name="ring" value="2" checked>2</label>
      <label><input type="radio" name="ring" value="3">3</label>
      <label><input type="radio" name="ring" value="4">4</label>
      <label><input type="radio" name="ring" value="5">5</label>
      <label><input type="radio" name="ring" value="ray">луч</label>
      <label><input type="radio" name="ring" value="label">подпись</label>
    </div>
    <div>глиф:</div><input id="g" style="width:100%;margin:4px 0" placeholder="o">
    <button id="ctr">центр (клик по цветку)</button>
    <button id="undo">отменить</button>
    <button id="clear">очистить всё</button>
    <div id="n" style="font-size:12px;color:#555"></div>
  </div>
</div>
<script>
const IMG="__IMAGE__";
const c=document.getElementById("c"), x=c.getContext("2d");
const img=new Image(); let pts=[], center=null, mode="ring";
const $=id=>document.getElementById(id);
img.onload=()=>{c.width=img.width;c.height=img.height;draw();};img.src=IMG;
function draw(){
  x.clearRect(0,0,c.width,c.height); x.drawImage(img,0,0);
  if(center){x.strokeStyle="#c0392b";x.beginPath();x.arc(center.x,center.y,8,0,7);x.stroke();}
  const col={2:"#1f77b4",3:"#2ca02c",4:"#d62728",5:"#9467bd",ray:"#8c564b",label:"#e377c2"};
  pts.forEach(p=>{x.fillStyle=col[p.ring]||"#333";x.beginPath();
    x.arc(p.x,p.y,7,0,7);x.fill();x.font="28px system-ui";
    x.fillText(p.angle.toFixed(0)+"\u00b0",p.x+10,p.y-8);});
  $("n").textContent="точек: "+pts.length+(center?" \u00b7 центр "+center.x.toFixed(0)+","+center.y.toFixed(0):"");
}
function add(p){
  const ring=document.querySelector('input[name="ring"]:checked').value;
  const glyph=$("g").value.trim();
  let angle=0,radius=0;
  if(center){const dx=p.x-center.x,dy=center.y-p.y;angle=(Math.atan2(dy,dx)*180/Math.PI+360)%360;radius=Math.hypot(dx,dy);}
  const row={ring,glyph,x:p.x,y:p.y,radius:+radius.toFixed(1),angle:+angle.toFixed(1)};
  pts.push(row);draw();
  fetch("/points",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(row)});
}
function load(){fetch("/points").then(r=>r.json()).then(d=>{pts=d;draw();});}
c.onclick=e=>{const r=c.getBoundingClientRect();
  const p={x:(e.clientX-r.left)*c.width/r.width,y:(e.clientY-r.top)*c.height/r.height};
  if(mode==="center"){center=p;mode="ring";$("ctr").textContent="центр (клик по цветку)";draw();return;}
  if(!center){alert("сначала поставь центр");return;} add(p);};
$("ctr").onclick=()=>{mode="center";$("ctr").textContent="кликни по центру";};
$("undo").onclick=()=>{fetch("/undo",{method:"POST"}).then(()=>{pts.pop();draw();});};
$("clear").onclick=()=>{if(confirm("удалить все точки?")){fetch("/clear",{method:"POST"}).then(load);}};
load();
</script></body></html>
"""
