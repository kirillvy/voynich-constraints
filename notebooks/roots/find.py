"""Поиск: основы-кандидаты, страницы-кандидаты, вхождения и контекст."""
from __future__ import annotations

from notebooks.core.records import records as manuscript_records
from notebooks.jars.jars import alternatives
from notebooks.roots.tables import WORD_BOXES, _read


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


def word_boxes_on_page(base: str, page: str, limit: int = 50) -> list[dict[str, object]]:
    """Рамки вхождений основы на странице, в процентах от Yale-скана."""
    out: list[dict[str, object]] = []
    for row in crop_occurrences(base, page, limit=limit):
        raw = row.get("box")
        box: dict[str, object] = raw if isinstance(raw, dict) else {}
        try:
            iw, ih = int(str(box["image_width"])), int(str(box["image_height"]))
            x, y, w, h = (int(float(str(box[k]))) for k in ("x", "y", "w", "h"))
        except (KeyError, TypeError, ValueError):
            continue
        if iw <= 0 or ih <= 0:
            continue
        out.append({
            "image": str(box.get("image") or ""),
            "x": f"{100 * x / iw:.2f}",
            "y": f"{100 * y / ih:.2f}",
            "w": f"{100 * w / iw:.2f}",
            "h": f"{100 * h / ih:.2f}",
            "text": row.get("text", ""),
            "line_id": row.get("line_id", ""),
            "token_index": row.get("token_index", ""),
        })
    return out


def page_text(page: str, limit: int = 12) -> str:
    """Первые строки страницы (для быстрого просмотра без картинки)."""
    lines = [r for r in manuscript_records() if r["page_id"] == page][:limit]
    return "\n".join(f"{r['line_id']}: {' '.join(r.get('tokens') or [])}" for r in lines)
