"""Схема секторов `f57v`: кольца развёрнуты в полосы по углу (SVG).

Слева-направо — угол 0…360°. Четыре полосы — R1 (внутреннее), R2, R3 (68 слотов
reader'а), R4 (внешнее). Слово — штрих с подписью шрифтом Войнича; пунктир —
границы секторов R3. Видно, попадают ли слова колец на одни углы и как секторы
разных колец соотносятся.

Выход — `results/figures/f57v_sectors_plot.svg`.
"""

from __future__ import annotations

import argparse
import collections
import csv
import math
from pathlib import Path

from scripts import REPO

POINTS = Path(REPO) / "data" / "annotations" / "f57v_points3.tsv"
SLOTS = Path(REPO) / "data" / "external" / "f57v_addressed_tokens.tsv"
OUT = Path(REPO) / "results" / "figures" / "f57v_sectors_plot.svg"
POLAR = Path(REPO) / "results" / "figures" / "f57v_sectors_polar.svg"
SECT = Path(REPO) / "data" / "annotations" / "f57v_sectors.tsv"  # старты колец
SPOKES = Path(REPO) / "data" / "annotations" / "f57v_radii.tsv"  # спицы (радиусы)
R3_SHIFT = 14.0  # слоты reader'а сидят выше строки на столько px
CENTER = Path(REPO) / "data" / "annotations" / "f57v_center.tsv"  # центр колеса
BANDS = Path(REPO) / "data" / "annotations" / "f57v_bands.tsv"    # низ/верх полос
BOUNDS = (213.5, 314.2, 44.7, 128.1)  # запасные: из слотов R3
W, X0, X1, BAND, TOP = 1500, 60, 1440, 170, 40
FONT = "'Voynich EVA','VoynichEVA','Voynich Unicode',serif"


def _screen(a: float) -> float:
    """Угол разметки (север 90°, против часовой) → экранный (ось Y вниз)."""
    return (360.0 - a) % 360.0


def _angles(path: Path) -> list[float]:
    """Углы из TSV в порядке файла."""
    if not path.exists():
        return []
    return [float(r["angle"]) for r in csv.DictReader(open(path, encoding="utf-8"), delimiter="\t")
            if r.get("angle")]


def bands() -> dict[str, tuple[float, float]]:
    """Низ и верх каждой полосы (радиусы от центра)."""
    if not BANDS.exists():
        return {}
    out: dict[str, dict[str, float]] = {}
    with open(BANDS, encoding="utf-8") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            out.setdefault(row["ring"], {})[row["side"]] = float(row["radius"])
    return {r: (v.get("низ", 0.0), v.get("верх", 0.0)) for r, v in out.items()}


def radii() -> dict[str, float]:
    """Середины полос; если разметки нет — старые значения."""
    bd = bands()
    base = {"R1": 367.0, "R2": 474.0, "R3": 616.0, "R4": 735.0}
    return {r: (sum(bd[r]) / 2 if r in bd else base[r]) for r in base}


def bounds() -> tuple[float, ...]:
    """Спицы (радиусы) — если размечены; иначе реконструкция из слотов R3."""
    return tuple(sorted(_angles(SPOKES))) or BOUNDS


def starts() -> list[float]:
    """Углы начал текста: R1, R2, R3, R4 — порядок кликов в ноутбуке."""
    return _angles(SECT)


def words() -> dict[str, list[tuple[float, str]]]:
    """Углы и слова ручной разметки R1/R2/R4."""
    by: dict[str, list[tuple[float, str]]] = collections.defaultdict(list)
    with open(POINTS, encoding="utf-8") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            by[row["ring"]].append((float(row["angle"]), row["glyph"]))
    return {k: sorted(v) for k, v in by.items()}

def slots() -> list[tuple[float, str]]:
    """Углы и знаки 68 слотов R3 от центра reader'а."""
    cx0, cy0, out = 1146.0, 954.0, {}
    with open(SLOTS, encoding="utf-8") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            if not row.get("cycle", "").strip():
                continue
            dx = float(row["cx"]) - cx0
            dy = cy0 - float(row["cy"])
            a = round((math.degrees(math.atan2(dy, dx)) + 360) % 360, 1)
            out[a] = row["raw"]
    return sorted(out.items())

def draw(by: dict[str, list[tuple[float, str]]], slot_angles: list[tuple[float, str]]) -> str:
    """SVG: четыре полосы с штрихами, подписями и границами секторов."""
    h = 4 * BAND + 90
    el = [(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" '
          'font-family="Georgia,serif">'),
          f'<rect width="{W}" height="{h}" fill="#fff"/>']

    def x_of(a: float) -> float:
        return X0 + a / 360 * (X1 - X0)

    sb = list(bounds())
    st = starts()
    for i, (a, b) in enumerate(zip(sb, sb[1:] + [sb[0] + 360])):
        if i % 2:
            el.append(f'<rect x="{x_of(a):.0f}" y="26" width="{x_of(b) - x_of(a):.0f}" '
                      f'height="{4 * BAND + 24}" fill="#f6f6f6"/>')
    for b in sb:
        x = x_of(b)
        el.append(f'<line x1="{x:.0f}" y1="26" x2="{x:.0f}" y2="{4 * BAND + 50}" '
                  'stroke="#c0392b" stroke-dasharray="6 5" stroke-width="1.5"/>')
        el.append(f'<text x="{x + 3:.0f}" y="20" font-size="12" fill="#c0392b">{b:.0f}°</text>')
    st = starts()
    for i, b in enumerate(st):
        x = x_of(b)
        y = TOP + i * BAND + 70
        el.append(f'<line x1="{x:.0f}" y1="{y - 26}" x2="{x:.0f}" y2="{y + 26}" '
                  'stroke="#1b7f3b" stroke-width="2"/>')
        el.append(f'<text x="{x + 3:.0f}" y="{y - 30}" font-size="10" fill="#1b7f3b">'
                  f'старт {b:.0f}°</text>')

    order = (("R1", "R1 — внутреннее"), ("R2", "R2"),
             ("R3", "R3 — 68 слотов (reader)"), ("R4", "R4 — внешнее"))
    for i, (ring, title) in enumerate(order):
        y = TOP + i * BAND + 70
        el.append(f'<line x1="{X0}" y1="{y}" x2="{X1}" y2="{y}" stroke="#ccc"/>')
        el.append(f'<text x="{X0}" y="{y - 40}" font-size="15" fill="#222">{title}</text>')
        for a in range(0, 360, 30):
            el.append(f'<text x="{x_of(a):.0f}" y="{y - 52}" font-size="9" fill="#aaa">{a}</text>')
        if ring == "R3":
            for a, g in slot_angles:
                x = x_of(a)
                el.append(f'<line x1="{x:.0f}" y1="{y - 7}" x2="{x:.0f}" y2="{y + 7}" '
                          'stroke="#8a4b00" stroke-width="1"/>')
                el.append(f'<text x="{x:.1f}" y="{y + 18}" font-size="8" fill="#5a3500" '
                          f'font-family="{FONT}" transform="rotate(-62 {x:.1f} {y + 18})">{g}</text>')
            continue
        for a, g in by[ring]:
            x = x_of(a)
            el.append(f'<line x1="{x:.1f}" y1="{y - 11}" x2="{x:.1f}" y2="{y + 11}" '
                      'stroke="#1f77b4" stroke-width="1.3"/>')
            el.append(f'<text x="{x:.1f}" y="{y + 20}" font-size="11" fill="#1f3b6b" '
                      f'font-family="{FONT}" transform="rotate(-62 {x:.1f} {y + 20})">{g}</text>')
    el.append("</svg>")
    return "\n".join(el)

def polar(by: dict[str, list[tuple[float, str]]], slot_angles: list[tuple[float, str]]) -> str:
    """Полярная схема: концентрические кольца, секторы, штрихи слов."""
    cx, cy, k = 620, 460, 0.55
    rad = radii()
    el = [('<svg xmlns="http://www.w3.org/2000/svg" width="1240" height="920" '
          'font-family="Georgia,serif">'),
          '<rect width="1240" height="920" fill="#fff"/>']

    def pt(r: float, a: float) -> tuple[float, float]:
        t = math.radians(a)
        return cx + r * k * math.cos(t), cy - r * k * math.sin(t)

    sb = list(bounds())
    st = starts()
    for i, (a, b) in enumerate(zip(sb, sb[1:] + [sb[0] + 360])):
        if i % 2:
            p1, p2 = pt(420, a), pt(420, b)
            large = 1 if b - a > 180 else 0
            el.append(f'<path d="M {cx} {cy} L {p1[0]:.0f} {p1[1]:.0f} '
                      f'A {420 * k:.0f} {420 * k:.0f} 0 {large} 1 {p2[0]:.0f} {p2[1]:.0f} Z" '
                      'fill="#f4f4f4" stroke="none"/>')
    for b in sb:
        p = pt(420, b)
        el.append(f'<line x1="{cx}" y1="{cy}" x2="{p[0]:.0f}" y2="{p[1]:.0f}" '
                  'stroke="#c0392b" stroke-dasharray="5 4" stroke-width="1.4"/>')
    for i, ring in enumerate(("R1", "R2", "R3", "R4")):
        if i >= len(st):
            break
        r0 = rad[ring]
        p1, p2 = pt(r0 - 10, st[i]), pt(r0 + 10, st[i])
        el.append(f'<line x1="{p1[0]:.0f}" y1="{p1[1]:.0f}" x2="{p2[0]:.0f}" y2="{p2[1]:.0f}" '
                  'stroke="#1b7f3b" stroke-width="2.4"/>')
    for ring, r in rad.items():
        el.append(f'<circle cx="{cx}" cy="{cy}" r="{r * k:.0f}" fill="none" stroke="#bbb"/>')
        el.append(f'<text x="{cx - r * k - 6:.0f}" y="{cy + 4:.0f}" font-size="11" fill="#666" '
                  f'text-anchor="end">{ring}</text>')
    for a, g in slot_angles:
        p1, p2 = pt(rad["R3"] - 8, a), pt(rad["R3"] + 8, a)
        el.append(f'<line x1="{p1[0]:.0f}" y1="{p1[1]:.0f}" x2="{p2[0]:.0f}" y2="{p2[1]:.0f}" '
                  'stroke="#8a4b00"/>')
        q = pt(rad["R3"] + 22, a)
        el.append(f'<text x="{q[0]:.0f}" y="{q[1]:.0f}" font-size="9" fill="#5a3500" '
                  f'font-family="{FONT}" text-anchor="middle" '
                  f'transform="rotate({90 - a:.0f} {q[0]:.0f} {q[1]:.0f})">{g}</text>')
    for ring in ("R1", "R2", "R4"):
        for a, g in by[ring]:
            p1, p2 = pt(rad[ring] - 10, a), pt(rad[ring] + 10, a)
            el.append(f'<line x1="{p1[0]:.0f}" y1="{p1[1]:.0f}" x2="{p2[0]:.0f}" y2="{p2[1]:.0f}" '
                      'stroke="#1f77b4" stroke-width="1.2"/>')
            q = pt(rad[ring] + 26, a)
            el.append(f'<text x="{q[0]:.0f}" y="{q[1]:.0f}" font-size="10" fill="#1f3b6b" '
                      f'font-family="{FONT}" text-anchor="middle" '
                      f'transform="rotate({90 - a:.0f} {q[0]:.0f} {q[1]:.0f})">{g}</text>')
    for b in sb:
        el.append(f'<text x="{pt(432, b)[0]:.0f}" y="{pt(432, b)[1]:.0f}" font-size="12" '
                  f'fill="#c0392b">{b:.0f}°</text>')
    el.append("</svg>")
    return "\n".join(el)

def overlay() -> str:
    """Наложение колец, спиц и стартов на скан."""
    import csv

    by: dict[str, list[tuple[float, float]]] = {}
    with open(POINTS, encoding="utf-8") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            by.setdefault(row["ring"], []).append((float(row["x"]), float(row["y"])))
    bd = bands()
    rad: dict[str, float] = {}
    centers: list[tuple[float, float]] = []
    for ring, pts in by.items():
        n = len(pts)
        mx = sum(q[0] for q in pts) / n
        my = sum(q[1] for q in pts) / n
        a11 = sum((q[0] - mx) ** 2 for q in pts)
        a12 = sum((q[0] - mx) * (q[1] - my) for q in pts)
        a22 = sum((q[1] - my) ** 2 for q in pts)
        r1 = sum((q[0] - mx) * ((q[0] - mx) ** 2 + (q[1] - my) ** 2) for q in pts)
        r2 = sum((q[1] - my) * ((q[0] - mx) ** 2 + (q[1] - my) ** 2) for q in pts)
        det = a11 * a22 - a12 * a12
        aa = (r1 * a22 - r2 * a12) / det
        bb = (a11 * r2 - a12 * r1) / det
        cx0, cy0 = mx + aa, my + bb
        centers.append((cx0, cy0))
        rad[ring] = sum(math.dist((cx0, cy0), q) for q in pts) / n
    cx, cy = 1151.0, 955.0
    if CENTER.exists():
        with open(CENTER, encoding="utf-8") as fh:
            row = next(csv.DictReader(fh, delimiter="\t"))
            cx, cy = float(row["x"]), float(row["y"])
    for ring, pts in by.items():
        rad[ring] = sum(math.dist((cx, cy), q) for q in pts) / len(pts)
    rad["R3"] = 616.0
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="2000" height="2489">',
             '<image href="../../data/external/f57v/source.jpg" width="2000" height="2489"/>']
    for ring in ("R4", "R3", "R2", "R1"):
        if ring in bd:
            lo, hi = bd[ring]
            r = (lo + hi) / 2
            for rr, st in ((lo, "#94a3b8"), (hi, "#94a3b8")):
                parts.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{rr:.0f}" fill="none" '
                             'stroke="#94a3b8" stroke-width="1" opacity=".6" stroke-dasharray="6 6"/>')
            rad[ring] = r
        else:
            r = rad[ring]
        parts.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{r:.0f}" fill="none" '
                     'stroke="#1d4ed8" stroke-width="2" opacity=".55"/>')
        parts.append(f'<text x="{cx:.0f}" y="{cy - r - 6:.0f}" font-size="18" fill="#1d4ed8" '
                     f'text-anchor="middle">{ring}</text>')
    for b in sorted(bounds()):
        x = cx + 1200 * math.cos(math.radians(b))
        y = cy + 1200 * math.sin(math.radians(b))
        parts.append(f'<line x1="{cx:.0f}" y1="{cy:.0f}" x2="{x:.0f}" y2="{y:.0f}" '
                     'stroke="#dc2626" stroke-width="2.5" stroke-dasharray="10 7" opacity=".75"/>')
    for ring, ang in zip(("R1", "R2", "R3", "R4"), starts(), strict=False):
        r = rad[ring]
        px1, py1 = cx + (r - 14) * math.cos(math.radians(ang)), cy + (r - 14) * math.sin(math.radians(ang))
        px2, py2 = cx + (r + 14) * math.cos(math.radians(ang)), cy + (r + 14) * math.sin(math.radians(ang))
        parts.append(f'<line x1="{px1:.0f}" y1="{py1:.0f}" x2="{px2:.0f}" y2="{py2:.0f}" '
                     'stroke="#16a34a" stroke-width="4"/>')
    parts.append("</svg>")
    return "".join(parts)




def text_overlay() -> str:
    """Транскрипция поверх скана шрифтом Войнича — сравнить с рукописью."""
    import csv

    cx, cy = 1151.0, 955.0
    if CENTER.exists():
        row = next(csv.DictReader(open(CENTER, encoding="utf-8"), delimiter="\t"))
        cx, cy = float(row["x"]), float(row["y"])
    img = "file://" + str((Path(REPO) / "data" / "external" / "f57v" / "source.jpg").resolve())
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="2000" height="2489">',
             f'<image href="{img}" width="2000" height="2489"/>']
    # глифы R1/R2/R4 — координаты кликов
    with open(POINTS, encoding="utf-8") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            x, y = float(row["x"]), float(row["y"])
            a = math.degrees(math.atan2(cy - y, x - cx))
            parts.append(f'<text x="{x:.0f}" y="{y:.0f}" font-size="34" fill="#1d4ed8" '
                         f'font-family="VoynichEVA" text-anchor="middle" dominant-baseline="central" '
                         f'transform="rotate({90 - a:.1f} {x:.0f} {y:.0f})">{row["glyph"]}</text>')
    # R3 — слоты reader'а
    slots = Path(REPO) / "data" / "external" / "f57v_addressed_tokens.tsv"
    if slots.exists():
        with open(slots, encoding="utf-8") as fh:
            for row in csv.DictReader(fh, delimiter="\t"):
                x0, y0 = float(row["cx"]), float(row["cy"])
                d = math.dist((cx, cy), (x0, y0)) or 1.0
                k = (d - R3_SHIFT) / d              # слоты reader'а на 7 px выше строки
                x, y = cx + (x0 - cx) * k, cy + (y0 - cy) * k
                a = math.degrees(math.atan2(cy - y, x - cx))
                g = row["raw"].split(".")[0][:6]
                parts.append(f'<text x="{x:.0f}" y="{y:.0f}" font-size="30" fill="#b45309" '
                             f'font-family="VoynichEVA" text-anchor="middle" dominant-baseline="central" '
                             f'transform="rotate({90 - a:.1f} {x:.0f} {y:.0f})">{g}</text>')
    parts.append("</svg>")
    return "".join(parts)


def main(argv: list[str] | None = None) -> None:
    """Собрать обе схемы."""
    ap = argparse.ArgumentParser(description=__doc__)
    ap.parse_args(argv)
    by, sl = words(), slots()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(draw(by, sl), encoding="utf-8")
    POLAR.write_text(polar(by, sl), encoding="utf-8")
    print(f"схемы: {OUT.name}, {POLAR.name}")
    (OUT.parent / "f57v_sectors_overlay.svg").write_text(overlay(), encoding="utf-8")
    (OUT.parent / "f57v_overlay_text.svg").write_text(text_overlay(), encoding="utf-8")


if __name__ == "__main__":
    main()
