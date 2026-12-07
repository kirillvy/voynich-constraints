"""Таблицы сканов и подписей: пути, чтение, запись.

Все файлы — в `data/images/`; запись атомарная (временный файл + rename)."""
from __future__ import annotations

import csv
from datetime import UTC, datetime
from pathlib import Path

from notebooks.core.config import LABELS_PATH
from notebooks.jars.labels import jar_labels

REPO = Path(__file__).resolve().parents[2]


IMAGE_DIR = REPO / "data" / "third_party" / "voynich-images"


YALE_DIR = REPO / "data" / "third_party" / "yale-pages"


IMAGE_DIRS = (IMAGE_DIR, YALE_DIR)


IMAGE_PAGES = REPO / "data" / "images" / "image_pages.tsv"


IMAGE_ORDER = REPO / "data" / "images" / "image_order.tsv"


JAR_BOXES = REPO / "data" / "images" / "jar_boxes.tsv"


WORD_BOXES = REPO / "data" / "images" / "word_boxes.tsv"


FOLDOUT_PANELS = REPO / "data" / "images" / "foldout_panels.tsv"


JAR_MATCHES = REPO / "data" / "images" / "jar_matches.tsv"


IMAGE_PAGE_COLUMNS = ("page", "image", "note", "updated")


JAR_BOX_COLUMNS = ("label", "image", "x", "y", "w", "h", "note", "updated")


JAR_MATCH_COLUMNS = ("label", "base", "page", "verdict", "note", "updated")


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
    by_page: dict[str, dict[str, str]] = {
        row["page"]: row for row in rows if row.get("page")
    }
    by_page[page] = {
        "page": page,
        "image": image,
        "note": note or by_page.get(page, {}).get("note", ""),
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
    by_label: dict[str, dict[str, str]] = {
        row["label"]: row for row in rows if row.get("label")
    }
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
    """Все подписи страницы (объекты и банки) по порядку строк."""
    rows = _read(Path(LABELS_PATH))
    return [item for item in rows if item.get("page") == page]


def foldout_panels() -> dict[str, dict[str, str]]:
    return {row["page"]: row for row in _read(FOLDOUT_PANELS) if row.get("page")}


def foldout_panel(page: str) -> dict[str, str]:
    return foldout_panels().get(page, {})


def matches() -> list[dict[str, str]]:
    return _read(JAR_MATCHES)


def save_match(label: str, base: str, page: str, verdict: str, note: str = "") -> None:
    allowed = {"похоже", "не похоже", "позже"}
    if verdict not in allowed:
        raise ValueError(f"verdict: {sorted(allowed)}")
    rows = _read(JAR_MATCHES)
    by_key = {(r.get("label"), r.get("base")): r for r in rows}
    by_key[(label, base)] = {
        "label": label,
        "base": base,
        "page": page,
        "verdict": verdict,
        "note": note,
        "updated": _now(),
    }
    _write(JAR_MATCHES, JAR_MATCH_COLUMNS, [by_key[k] for k in sorted(by_key)])


def _now() -> str:

    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
