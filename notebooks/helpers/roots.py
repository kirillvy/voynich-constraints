"""Подбор корней: страница банки, рамка подписи и страницы-кандидаты.

Для 32 из 42 подписей bbox уже известен: `crop_manifest_sealed.tsv` из
`LeonidMolchanov1987/voynich-decode-data` даёт `native_bbox` и `source_url`,
а `jar_boxes.tsv` хранит пересчёт в проценты. Для остальных 10 подпись
обводится вручную; рамка запоминается в том же `jar_boxes.tsv`.

Скан не режется и не перерисовывается: поверх `<img>` ставится абсолютный
красный прямоугольник, поэтому координаты остаются в процентах от картинки.
Картинки берутся из двух каталогов: `yale-pages/` (нативные Yale IIIF, с
точными bbox) и `voynich-images/` (208 сканов Astrid64, без привязки к фолио).
"""

from __future__ import annotations

import csv
from datetime import UTC
from pathlib import Path
from urllib.parse import quote

from .jars import alternatives, jar_labels
from .records import records as manuscript_records

REPO = Path(__file__).resolve().parents[2]
IMAGE_DIR = REPO / "data" / "third_party" / "voynich-images"
YALE_DIR = REPO / "data" / "third_party" / "yale-pages"
IMAGE_DIRS = (IMAGE_DIR, YALE_DIR)
IMAGE_PAGES = REPO / "data" / "annotations" / "image_pages.tsv"
IMAGE_ORDER = REPO / "data" / "annotations" / "image_order.tsv"
JAR_BOXES = REPO / "data" / "annotations" / "jar_boxes.tsv"
WORD_BOXES = REPO / "data" / "annotations" / "word_boxes.tsv"
FOLDOUT_PANELS = REPO / "data" / "annotations" / "foldout_panels.tsv"
ROOT_MATCHES = REPO / "data" / "annotations" / "root_matches.tsv"

IMAGE_PAGE_COLUMNS = ("page", "image", "note", "updated")
JAR_BOX_COLUMNS = ("label", "image", "x", "y", "w", "h", "note", "updated")
ROOT_MATCH_COLUMNS = ("label", "base", "page", "verdict", "note", "updated")


def _image_path(image: str) -> Path | None:
    for directory in IMAGE_DIRS:
        path = directory / image
        if path.is_file():
            return path
    return None


def image_files() -> list[str]:
    """Имена сканов: сначала нативные Yale-страницы, затем Astrid64."""
    names: list[str] = []
    for directory in IMAGE_DIRS:
        if directory.is_dir():
            names.extend(sorted(p.name for p in directory.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png"}))
    return names


def _read(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def _write(path: Path, columns: tuple[str, ...], rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=columns, delimiter="\t", lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({c: row.get(c, "") for c in columns})


def page_images() -> dict[str, str]:
    return {row["page"]: row["image"] for row in _read(IMAGE_PAGES) if row.get("page") and row.get("image")}


def pages_for_image(image: str) -> list[str]:
    """Все фолио, привязанные к одному скану (у фолдаута их несколько)."""
    return sorted(page for page, name in page_images().items() if name == image)


def image_order() -> dict[str, str]:
    """Фолио/разворот → номер скана Astrid64 (001.jpg … 208.jpg)."""
    return {row["page"]: row["image"] for row in _read(IMAGE_ORDER) if row.get("page") and row.get("image")}


def image_for_page(page: str) -> str:
    """Сначала явная привязка (Yale), затем порядок сканов Astrid64."""
    explicit = page_images().get(page, "")
    if explicit:
        return explicit
    order = image_order()
    if page in order:
        return order[page]
    base = page.rstrip("0123456789")
    if base in order:
        return order[base]
    # разворот вида f88v-89r содержит нужную страницу
    for name, image in order.items():
        if "-" in name and page in name.split("-"):
            return image
    return ""


def save_page_image(page: str, image: str, note: str = "") -> None:
    if image and image not in image_files():
        raise ValueError(f"нет такого скана: {image}")
    rows = _read(IMAGE_PAGES)
    by_page = {row.get("page"): row for row in rows}
    by_page[page] = {
        "page": page,
        "image": image,
        "note": note,
        "updated": _now(),
    }
    _write(IMAGE_PAGES, IMAGE_PAGE_COLUMNS, [by_page[p] for p in sorted(by_page)])


def jar_boxes() -> dict[str, dict[str, str]]:
    return {row["label"]: row for row in _read(JAR_BOXES) if row.get("label")}


def jar_box(label: str) -> dict[str, str]:
    return jar_boxes().get(label, {})


def save_jar_box(label: str, image: str, x: float, y: float, w: float, h: float, note: str = "") -> None:
    if not label:
        raise ValueError("пустая подпись")
    if image and image not in image_files():
        raise ValueError(f"нет такого скана: {image}")
    if not (0 <= x <= 100 and 0 <= y <= 100 and 0 < w <= 100 and 0 < h <= 100):
        raise ValueError("координаты задаются в процентах: x,y 0..100; w,h 0..100")
    rows = _read(JAR_BOXES)
    by_label = {row.get("label"): row for row in rows}
    by_label[label] = {
        "label": label,
        "image": image,
        "x": f"{x:.1f}",
        "y": f"{y:.1f}",
        "w": f"{w:.1f}",
        "h": f"{h:.1f}",
        "note": note,
        "updated": _now(),
    }
    _write(JAR_BOXES, JAR_BOX_COLUMNS, [by_label[k] for k in sorted(by_label)])


def label_pages(label: str) -> list[str]:
    for item in jar_labels():
        if item["label"] == label:
            return [item["page"]]
    return []


def labels_on_page(page: str) -> list[dict[str, str]]:
    return [item for item in jar_labels() if item["page"] == page]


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
function vLensHide(img){var l=img.parentElement.querySelector('.v-lens'); if(l){l.style.display='none';}}
function vLensMove(e,img){
  var l=img.parentElement.querySelector('.v-lens'); if(!l){return;}
  var r=img.getBoundingClientRect(); var wr=img.parentElement.getBoundingClientRect();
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
    if box:
        try:
            x, y, w, h = (float(box[k]) for k in ("x", "y", "w", "h"))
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

def candidate_bases(label: str, limit: int = 8) -> list[str]:
    """Основы-кандидаты для подписи: сначала альтернативы, затем составные."""
    out: list[str] = []
    for item in alternatives(label, limit=limit):
        base = (item.get("base") or "").strip()
        if base and base not in out:
            out.append(base)
    return out


def candidate_pages(word: str, limit: int = 40) -> list[dict[str, object]]:
    """Страницы, где слово встречается; строки и позиции — для перехода к скану."""
    if not word:
        return []
    rows: list[dict[str, object]] = []
    seen: set[str] = set()
    for record in manuscript_records():
        tokens = record.get("tokens") or []
        if word not in tokens:
            continue
        page = record["page_id"]
        if page in seen:
            continue
        seen.add(page)
        rows.append({
            "page": page,
            "section": record.get("section", ""),
            "line_type": record.get("line_type", ""),
            "line_ids": [r["line_id"] for r in manuscript_records() if r["page_id"] == page and word in (r.get("tokens") or [])],
            "count": sum((r.get("tokens") or []).count(word) for r in manuscript_records() if r["page_id"] == page),
        })
        if len(rows) >= limit:
            break
    return rows




def foldout_panels() -> dict[str, dict[str, str]]:
    return {row["page"]: row for row in _read(FOLDOUT_PANELS) if row.get("page")}


def foldout_panel(page: str) -> dict[str, str]:
    return foldout_panels().get(page, {})


def word_boxes() -> list[dict[str, str]]:
    """Кропы слов из LeafHandForensics: line_id + индекс токена → bbox."""
    return _read(WORD_BOXES)


def word_box_index() -> dict[tuple[str, int], dict[str, str]]:
    return {(row["line_id"], int(row["token_index"])): row for row in word_boxes() if row.get("line_id") and row.get("token_index", "").isdigit()}


def crop_occurrences(base: str, page: str, limit: int = 8) -> list[dict[str, object]]:
    """Вхождения основы на странице с готовым bbox слова (если он есть)."""
    if not base or not page:
        return []
    parts = [p for p in base.split("+") if p]
    boxes = word_box_index()
    out: list[dict[str, object]] = []
    for record in manuscript_records():
        if record.get("page_id") != page:
            continue
        line_id = record["line_id"]
        for index, token in enumerate(record.get("tokens") or []):
            if token not in parts:
                continue
            box = boxes.get((line_id, index))
            if not box or box.get("text") != token:
                continue
            out.append({"line_id": line_id, "token_index": index, "text": token, "box": box})
            if len(out) >= limit:
                return out
    return out


def word_crop_html(row: dict[str, object], width: int = 220) -> str:
    """Один кроп слова: CSS-вырезка из нативного Yale-скана."""
    box = row.get("box") or {}
    try:
        x, y, w, h = (int(box[k]) for k in ("x", "y", "w", "h"))
        iw, ih = int(box["image_width"]), int(box["image_height"])
    except (KeyError, TypeError, ValueError):
        return "<span class='v-muted'>bbox нет</span>"
    if w <= 0 or h <= 0 or iw <= 0 or ih <= 0:
        return "<span class='v-muted'>bbox пуст</span>"
    display_w = width * iw / w
    display_h = width * h / w
    left = -display_w * x / iw
    top = -display_w * y / ih
    src = image_src(box["image"])
    caption = f"{row.get('line_id', '')}:{row.get('token_index', '')} · {row.get('text', '')}"
    return (
        f"<figure class='v-crop-card'><div class='v-crop' style='width:{width}px;height:{display_h:.1f}px'>"
        f"<img src='{src}' style='width:{display_w:.1f}px;left:{left:.1f}px;top:{top:.1f}px'>"
        f"</div><figcaption>{caption}</figcaption></figure>"
    )


def word_crops_html(base: str, page: str, limit: int = 8) -> str:
    """Галерея кропов похожего текста для выбранной основы и страницы."""
    rows = crop_occurrences(base, page, limit=limit)
    if not rows:
        return "<p class='v-muted'>кропов нет: для этой страницы/слова нет bbox в LeafHandForensics</p>"
    cards = "".join(word_crop_html(row, width=220) for row in rows)
    return f"<div class='v-crops'><p>кропы: {len(rows)}</p>{cards}</div>"



def word_boxes_on_page(base: str, page: str, limit: int = 50) -> list[dict[str, object]]:
    """Рамки вхождений основы на странице, в процентах от Yale-скана."""
    out: list[dict[str, object]] = []
    for row in crop_occurrences(base, page, limit=limit):
        box = row.get("box") or {}
        try:
            iw, ih = int(box["image_width"]), int(box["image_height"])
            x, y, w, h = (int(box[k]) for k in ("x", "y", "w", "h"))
        except (KeyError, TypeError, ValueError):
            continue
        if iw <= 0 or ih <= 0:
            continue
        out.append({
            "image": box.get("image", ""),
            "x": f"{100 * x / iw:.2f}",
            "y": f"{100 * y / ih:.2f}",
            "w": f"{100 * w / iw:.2f}",
            "h": f"{100 * h / ih:.2f}",
            "text": row.get("text", ""),
            "line_id": row.get("line_id", ""),
            "token_index": row.get("token_index", ""),
        })
    return out


def overlay_boxes_html(image: str, boxes: list[dict[str, object]], width: str = "560px", height: str = "720px", panel: dict[str, str] | None = None, caption: str = "") -> str:
    """Скан с несколькими рамками; приблизительные — жёлтые и с подписью."""
    if not image:
        return "<p class='v-muted'>скан не выбран</p>"
    if panel:
        try:
            px, py, pw, ph = (float(panel[k]) for k in ("x", "y", "w", "h"))
            iw, ih = float(panel["image_width"]), float(panel["image_height"])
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
            try:
                x, y, w, h = (float(box[k]) for k in ("x", "y", "w", "h"))
            except (KeyError, TypeError, ValueError):
                continue
            rx = (x * iw / 100 - px) / pw
            ry = (y * ih / 100 - py) / ph
            lx = (560 - panel_w) / 2 + rx * panel_w
            ly = (720 - panel_h) / 2 + ry * panel_h
            lw = w * iw / 100 / pw * panel_w
            lh = h * ih / 100 / ph * panel_h
            approx = "approx" in (box.get("note") or "") or "manual" in (box.get("note") or "")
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
            try:
                x, y, w, h = (float(box[k]) for k in ("x", "y", "w", "h"))
            except (KeyError, TypeError, ValueError):
                continue
            approx = "approx" in (box.get("note") or "") or "manual" in (box.get("note") or "")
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

def page_text(page: str, limit: int = 12) -> str:
    """Первые строки страницы (для быстрого просмотра без картинки)."""
    lines = [r for r in manuscript_records() if r["page_id"] == page][:limit]
    return "\n".join(f"{r['line_id']}: {' '.join(r.get('tokens') or [])}" for r in lines)


def save_match(label: str, base: str, page: str, verdict: str, note: str = "") -> None:
    allowed = {"похоже", "не похоже", "позже"}
    if verdict not in allowed:
        raise ValueError(f"verdict: {sorted(allowed)}")
    rows = _read(ROOT_MATCHES)
    by_key = {(r.get("label"), r.get("base")): r for r in rows}
    by_key[(label, base)] = {
        "label": label,
        "base": base,
        "page": page,
        "verdict": verdict,
        "note": note,
        "updated": _now(),
    }
    _write(ROOT_MATCHES, ROOT_MATCH_COLUMNS, [by_key[k] for k in sorted(by_key)])


def matches() -> list[dict[str, str]]:
    return _read(ROOT_MATCHES)


def _now() -> str:
    from datetime import datetime

    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


__all__ = [
    "IMAGE_DIR",
    "IMAGE_PAGES",
    "JAR_BOXES",
    "ROOT_MATCHES",
    "candidate_bases",
    "candidate_pages",
    "image_files",
    "image_for_page",
    "image_uri",
    "jar_box",
    "jar_boxes",
    "jar_labels",
    "label_pages",
    "labels_on_page",
    "matches",
    "overlay_html",
    "page_images",
    "page_text",
    "save_jar_box",
    "save_match",
    "save_page_image",
]
