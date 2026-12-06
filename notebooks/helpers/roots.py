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


def overlay_html(image: str, box: dict[str, str] | None = None, width: str = "900px") -> str:
    """Картинка скана с красной рамкой (координаты в процентах)."""
    if not image:
        return "<p class='v-muted'>скан не выбран</p>"
    rect = ""
    if box:
        try:
            x, y, w, h = (float(box[k]) for k in ("x", "y", "w", "h"))
        except (KeyError, ValueError):
            rect = ""
        else:
            rect = (
                f"<div style='position:absolute;left:{x:.2f}%;top:{y:.2f}%;"
                f"width:{w:.2f}%;height:{h:.2f}%;border:3px solid #d62728;"
                "box-shadow:0 0 0 1px #fff;box-sizing:border-box;pointer-events:none'></div>"
            )
    src = image_src(image)
    return (
        f"<div style='position:relative;display:inline-block;max-width:{width}'>"
        f"<img src='{src}' style='display:block;width:100%;height:auto'>"
        f"{rect}</div>"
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
