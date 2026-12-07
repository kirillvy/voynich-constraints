"""Показ скана: `<img>` с рамкой, лупой и вырезками слов.

Скан не режется и не перерисовывается; координаты — в процентах от картинки."""
from __future__ import annotations

from urllib.parse import quote

from notebooks.roots.find import crop_occurrences
from notebooks.roots.tables import REPO, _image_path


def _f(value: object) -> float:
    """Число из ячейки TSV; Pylance-safe приведение `object`."""
    return float(str(value))


def _i(value: object) -> int:
    return int(float(str(value)))


def image_src(image: str) -> str:
    """URL скана, который отдаёт Jupyter (без base64 и раздувания .ipynb)."""
    path = _image_path(image)
    if path is None:
        raise FileNotFoundError(f"нет скана: {image}")
    return "/files/" + quote(str(path.relative_to(REPO)))


image_uri = image_src


_LENS = """
<style>
.v-box-label{position:absolute;display:inline-block;transform:translateY(-120%);background:#fffbe6;color:#7a5a00;border:1px solid #d4a000;padding:2px 6px;font:22px/1.1 'Voynich EVA','VoynichEVA','Voynich Unicode',serif;white-space:nowrap;z-index:10}
.v-lens{position:absolute;display:none;width:320px;height:220px;border:2px solid #333;
border-radius:3px;box-shadow:0 2px 12px #0008;pointer-events:none;z-index:9;
background-repeat:no-repeat;background-color:#fff}
</style>
<script>
function vLensWrap(img){return img.closest('.v-crop-wrap')||img.parentElement;}
function vLensHide(img){var l=vLensWrap(img).querySelector('.v-lens'); if(l){l.style.display='none';}}
function vLensMove(e,img){
  var w=vLensWrap(img); var l=w.querySelector('.v-lens'); if(!l){return;}
  var r=img.getBoundingClientRect(); var wr=w.getBoundingClientRect();
  var x=e.clientX-r.left, y=e.clientY-r.top;
  var lw=l.offsetWidth||320, lh=l.offsetHeight||220, zoom=3.0;
  l.style.display='block';
  // картинка может быть сдвинута внутри контейнера (панель фолдаута) —
  // позицию лупы считаем от контейнера, а не от image.
  l.style.left=((r.left-wr.left)+x-lw/2)+'px';
  l.style.top=((r.top-wr.top)+y-lh/2)+'px';
  l.style.backgroundImage="url('"+img.src+"')";
  l.style.backgroundSize=(r.width*zoom)+'px '+(r.height*zoom)+'px';
  l.style.backgroundPosition=(-(x*zoom-lw/2))+'px '+(-(y*zoom-lh/2))+'px';
}
</script>
"""


def overlay_html(image: str, box: dict[str, str] | None = None, width: str = "900px", height: str = "", caption: str = "") -> str:
    """Картинка скана с рамкой (координаты в процентах)."""
    if not image:
        return "<p class='v-muted'>скан не выбран</p>"
    rect = ""
    x = y = w = h = 0.0
    if box:
        try:
            x, y, w, h = (_f(box[k]) for k in ("x", "y", "w", "h"))
        except (KeyError, ValueError):
            box = None
    if box:
        approx = "approx" in (box.get("note") or "") or "manual" in (box.get("note") or "")
        color = "#f0c000" if approx else "#d62728"
        rect = (
            f"<div style='position:absolute;left:{x:.2f}%;top:{y:.2f}%;"
            f"width:{w:.2f}%;height:{h:.2f}%;border:3px solid {color};"
            "box-shadow:0 0 0 1px #fff;box-sizing:border-box;pointer-events:none'></div>"
        )
        if caption:
            rect += f"<div class='v-box-label' style='left:{x:.2f}%;top:{y:.2f}%'>{caption}</div>"
    src = image_src(image)
    if height:
        style = f"height:{height};width:auto;max-width:{width};display:block"
    else:
        style = "width:100%;height:auto;display:block"
    wrapper = f"height:{height};max-width:{width}" if height else f"max-width:{width}"
    lens = "<div class='v-lens'></div>"
    return (
        f"{_LENS}<div class='v-scan' style='position:relative;display:inline-block;{wrapper}'>"
        f"<img src='{src}' style='{style}' onmousemove='vLensMove(event,this)' onmouseleave='vLensHide(this)'>"
        f"{rect}{lens}</div>"
    )


def overlay_boxes_html(image: str, boxes: list[dict[str, object]], width: str = "560px", height: str = "720px", panel: dict[str, str] | None = None, caption: str = "") -> str:
    """Скан с несколькими рамками; приблизительные — жёлтые и с подписью."""
    if not image:
        return "<p class='v-muted'>скан не выбран</p>"
    px = py = pw = ph = iw = ih = 0.0
    if panel:
        try:
            px, py, pw, ph = (_f(panel[k]) for k in ("x", "y", "w", "h"))
            iw, ih = _f(panel["image_width"]), _f(panel["image_height"])
        except (KeyError, ValueError):
            panel = None
    rects = ""
    label_html = ""
    if panel:
        scale = min(560 / pw, 720 / ph)
        panel_w, panel_h = pw * scale, ph * scale
        left = (560 - panel_w) / 2 - px * scale
        top = (720 - panel_h) / 2 - py * scale
        style = f"width:{iw * scale:.1f}px;position:absolute;left:{left:.1f}px;top:{top:.1f}px;max-width:none"
        wrapper = f"height:{height};width:{width}"
        for box in boxes:
            x = y = w = h = 0.0
            try:
                x, y, w, h = (_f(box[k]) for k in ("x", "y", "w", "h"))
            except (KeyError, TypeError, ValueError):
                continue
            rx = (x * iw / 100 - px) / pw
            ry = (y * ih / 100 - py) / ph
            lx = (560 - panel_w) / 2 + rx * panel_w
            ly = (720 - panel_h) / 2 + ry * panel_h
            lw = w * iw / 100 / pw * panel_w
            lh = h * ih / 100 / ph * panel_h
            note = str(box.get("note") or "")
            approx = "approx" in note or "manual" in note
            color = "#f0c000" if approx else "#d62728"
            rects += (
                f"<div style='position:absolute;left:{lx:.1f}px;top:{ly:.1f}px;"
                f"width:{lw:.1f}px;height:{lh:.1f}px;border:3px solid {color};"
                "box-shadow:0 0 0 1px #fff;box-sizing:border-box;pointer-events:none'></div>"
            )
            if caption and not label_html:
                label_html = f"<div class='v-box-label' style='left:{lx:.1f}px;top:{ly:.1f}px'>{caption}</div>"
    else:
        style = f"height:{height};width:auto;max-width:{width};display:block"
        wrapper = f"height:{height};max-width:{width}"
        for box in boxes:
            x = y = w = h = 0.0
            try:
                x, y, w, h = (_f(box[k]) for k in ("x", "y", "w", "h"))
            except (KeyError, TypeError, ValueError):
                continue
            note = str(box.get("note") or "")
            approx = "approx" in note or "manual" in note
            color = "#f0c000" if approx else "#d62728"
            rects += (
                f"<div style='position:absolute;left:{x:.2f}%;top:{y:.2f}%;"
                f"width:{w:.2f}%;height:{h:.2f}%;border:3px solid {color};"
                "box-shadow:0 0 0 1px #fff;box-sizing:border-box;pointer-events:none'></div>"
            )
            if caption and not label_html:
                label_html = f"<div class='v-box-label' style='left:{x:.2f}%;top:{y:.2f}%'>{caption}</div>"
    src = image_src(image)
    return (
        f"{_LENS}<div class='v-scan' style='position:relative;display:inline-block;overflow:hidden;{wrapper}'>"
        f"<img src='{src}' style='{style}' onmousemove='vLensMove(event,this)' onmouseleave='vLensHide(this)'>"
        f"{rects}{label_html}<div class='v-lens'></div></div>"
    )


def word_crop_html(row: dict[str, object], width: int = 220) -> str:
    """Один кроп слова: CSS-вырезка из нативного Yale-скана."""
    raw = row.get("box")
    box: dict[str, object] = raw if isinstance(raw, dict) else {}
    x = y = w = h = iw = ih = 0
    try:
        x, y, w, h = (_i(box[k]) for k in ("x", "y", "w", "h"))
        iw, ih = _i(box["image_width"]), _i(box["image_height"])
    except (KeyError, TypeError, ValueError):
        return "<span class='v-muted'>bbox нет</span>"
    if w <= 0 or h <= 0 or iw <= 0 or ih <= 0:
        return "<span class='v-muted'>bbox пуст</span>"
    display_w = width * iw / w
    display_h = width * h / w
    left = -display_w * x / iw
    top = -display_w * y / ih
    src = image_src(str(box.get("image") or ""))
    caption = f"{row.get('line_id', '')}:{row.get('token_index', '')} · {row.get('text', '')}"
    return _LENS + (
        f"<figure class='v-crop-card'><div class='v-crop-wrap' style='position:relative;width:{width}px'>"
        f"<div class='v-crop' style='width:{width}px;height:{display_h:.1f}px'>"
        f"<img src='{src}' style='width:{display_w:.1f}px;left:{left:.1f}px;top:{top:.1f}px'"
        f" onmousemove='vLensMove(event,this)' onmouseleave='vLensHide(this)'></div>"
        f"<div class='v-lens'></div></div>"
        f"<figcaption>{caption}</figcaption></figure>"
    )


def word_crops_html(base: str, page: str, limit: int = 8) -> str:
    """Галерея кропов похожего текста для выбранной основы и страницы."""
    rows = crop_occurrences(base, page, limit=limit)
    if not rows:
        return "<p class='v-muted'>кропов нет: для этой страницы/слова нет bbox в LeafHandForensics</p>"
    cards = "".join(word_crop_html(row, width=220) for row in rows)
    return f"<div class='v-crops'><p>кропы: {len(rows)}</p>{cards}</div>"


def overlay_eva_html(image: str, labels: list[dict[str, str]], width: str = "560px",
                     caption: str = "", active: str = "", total: int = 0,
                     index: int = 0) -> str:
    """Скан с EVA-подписями без рамок: расставлены по порядку (условно).

    Нужен там, где нет bbox: координат нет, поэтому подписи идут сверху вниз
    равномерно, чтобы было видно, какое слово искать в каком месте страницы.
    """
    if not image:
        return "<p class='v-muted'>скан не выбран</p>"
    src = image_src(image)
    n = max(1, total or len(labels))
    items = ""
    for i, row in enumerate(labels):
        y = ((index + i) + 0.5) / n * 100.0
        color = "color:#b00;border-color:#b00" if row.get("line_id") == active else ""
        items += (f"<span class='v-box-label' style='left:1%;top:{y:.2f}%;{color}'>"
                  f"{row.get('label', '')}</span>")
    note = f"<p class='v-muted'>{caption}</p>" if caption else ""
    return (f"{_LENS}<div class='v-scan' style='position:relative;display:inline-block;"
            f"max-width:{width}'>"
            f"<img src='{src}' style='width:100%;height:auto;display:block' "
            "onmousemove='vLensMove(event,this)' onmouseleave='vLensHide(this)'>"
            f"{items}<div class='v-lens'></div></div>{note}")


def region_crop_html(image: str, boxes: list[dict[str, object]], width: int = 560,
                     aspect: float = 1.0, caption: str = "", eva: str = "",
                     full_height: bool = False, extend_right: bool = False,
                     overlay_text: str = "", overlay_x: float = 0.0,
                     overlay_y: float = 0.0) -> str:
    """Вырезка области вокруг рамок (проценты): если у подписи нет своего bbox.

    `aspect` — отношение ширины к высоте скана (ширина/высота), чтобы посчитать
    высоту вырезки без чтения пикселей.
    """
    if not image:
        return "<p class='v-muted'>скан не выбран</p>"
    if isinstance(width, str):
        width = int(str(width).rstrip("px"))
    xs, ys, xe, ye = [], [], [], []
    for box in boxes:
        try:
            x, y, w, h = (float(str(box[k])) for k in ("x", "y", "w", "h"))
        except (KeyError, TypeError, ValueError):
            continue
        xs.append(x)
        ys.append(y)
        xe.append(x + w)
        ye.append(y + h)
    if not xs:
        return "<p class='v-muted'>рамок нет</p>"
    pad = 6.0
    x0 = max(0.0, min(xs) - pad)
    x1 = 100.0 if extend_right else min(100.0, max(xe) + pad)
    y0 = 0.0 if full_height else max(0.0, min(ys) - pad)
    y1 = 100.0 if full_height else min(100.0, max(ye) + pad)
    if x1 <= x0 or y1 <= y0:
        return "<p class='v-muted'>пустая область</p>"
    src = image_src(image)
    full_w = width * 100.0 / (x1 - x0)
    full_h = full_w / aspect if aspect else full_w
    region_h = full_h * (y1 - y0) / 100.0
    left = -full_w * x0 / 100.0
    top = -full_h * y0 / 100.0
    word = f"<span class='v-eva-word'>{eva}</span>" if eva else ""
    note = f"<figcaption>{word}{caption}</figcaption>" if (caption or eva) else ""
    tag = ""
    if overlay_text:
        lx = (overlay_x - x0) / (x1 - x0) * 100.0 if x1 > x0 else 0.0
        ly = (overlay_y - y0) / (y1 - y0) * 100.0 if y1 > y0 else 0.0
        lx = min(max(lx, 1.0), 55.0)
        ly = min(max(ly, 2.0), 99.0)
        tag = f"<div class='v-box-label' style='left:{lx:.1f}%;top:{ly:.1f}%'>{overlay_text}</div>"
    return _LENS + (f"<figure class='v-crop-card'><div class='v-crop-wrap' style='position:relative;width:{width}px'>"
            f"<div class='v-crop' style='width:{width}px;height:{region_h:.1f}px'>"
            f"<img src='{src}' style='width:{full_w:.1f}px;left:{left:.1f}px;top:{top:.1f}px'"
            f" onmousemove='vLensMove(event,this)' onmouseleave='vLensHide(this)'></div>"
            f"<div class='v-lens'></div>{tag}</div>{note}</figure>")
