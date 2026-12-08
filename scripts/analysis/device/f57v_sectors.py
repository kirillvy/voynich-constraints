"""Центр, углы и рисунок для колец f57v по координатам reader'а.

Вход — `data/external/f57v_addressed_tokens.tsv` (68 прямоугольников кольца `.3`
из публичного reader'а thevoynich.org). Выход — углы и SVG/PNG с секторами.
"""

from __future__ import annotations

import csv
import math
import pathlib

import numpy as np

from scripts import REPO

ROOT = pathlib.Path(REPO)

TOKENS = ROOT / "data" / "external" / "f57v_addressed_tokens.tsv"
IMAGE = ROOT / "data" / "external" / "f57v" / "source.jpg"
FIGURES = ROOT / "results" / "figures"
WIDTH, HEIGHT = 2000, 2489
COLORS = {1: "#e6194b", 2: "#3cb44b", 3: "#4363d8", 4: "#f58231"}


def load() -> list[dict]:
    """Строки TSV: адрес, цикл, слот, чтение, центр прямоугольника."""
    rows = []
    with TOKENS.open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle, delimiter="\t"):
            rows.append({"addr": row["address"], "cyc": int(row["cycle"]), "slot": int(row["slot"]),
                         "raw": row["raw"], "x": float(row["cx"]), "y": float(row["cy"])})
    return rows


def fit_circle(rows: list[dict]) -> tuple[float, float, float]:
    """Алгебраическая подгонка круга по центрам глифов (Kasa)."""
    xs = np.array([r["x"] for r in rows])
    ys = np.array([r["y"] for r in rows])
    matrix = np.array([[xs @ xs, xs @ ys, xs.sum()],
                       [xs @ ys, ys @ ys, ys.sum()],
                       [xs.sum(), ys.sum(), len(xs)]])
    rhs = np.array([xs @ (xs * xs + ys * ys), ys @ (xs * xs + ys * ys), (xs * xs + ys * ys).sum()])
    a, b, c = np.linalg.solve(matrix, rhs)
    cx, cy = a / 2, b / 2
    return cx, cy, math.sqrt(c + cx * cx + cy * cy)


def angles(rows: list[dict], cx: float, cy: float) -> None:
    """Добавляет к строкам угол (0–360, против часовой) и радиус."""
    for row in rows:
        row["ang"] = (math.degrees(math.atan2(row["y"] - cy, row["x"] - cx)) + 360) % 360
        row["rad"] = math.hypot(row["x"] - cx, row["y"] - cy)


def cycle_span(rows: list[dict], cycle: int) -> tuple[float, float]:
    """Диапазон углов цикла (с учётом перехода через 0 у цикла 2)."""
    cyc = sorted((r for r in rows if r["cyc"] == cycle), key=lambda r: r["slot"])
    return cyc[0]["ang"], cyc[-1]["ang"]


def figure(rows: list[dict], cx: float, cy: float) -> pathlib.Path:
    """SVG: картинка страницы, линии циклов, номера слотов, границы секторов."""
    head = f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}">'
    parts = [head,
             f'<image href="file://{IMAGE.resolve()}" width="{WIDTH}" height="{HEIGHT}"/>']
    for cycle, color in COLORS.items():
        cyc = sorted((r for r in rows if r["cyc"] == cycle), key=lambda r: r["slot"])
        points = " ".join(f"{r['x']:.0f},{r['y']:.0f}" for r in cyc)
        parts.append(f'<polyline fill="none" stroke="{color}" stroke-width="4" opacity="0.85" points="{points}"/>')
        for row in cyc:
            parts.append(f'<circle cx="{row["x"]:.0f}" cy="{row["y"]:.0f}" r="9" fill="{color}"/>')
            parts.append(f'<text x="{row["x"] + 11:.0f}" y="{row["y"] - 9:.0f}" '
                         + f'font-size="26" fill="{color}">S{row["slot"]}</text>')
    for start, _ in (cycle_span(rows, c) for c in range(1, 5)):
        edge = (start + 360) % 360
        x1, y1 = cx + 560 * math.cos(math.radians(edge)), cy - 560 * math.sin(math.radians(edge))
        x2, y2 = cx + 690 * math.cos(math.radians(edge)), cy - 690 * math.sin(math.radians(edge))
        parts.append(f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" '
                     + 'stroke="#000" stroke-width="3" stroke-dasharray="12,8"/>')
    parts.append("</svg>")
    path = FIGURES / "f57v_sectors.svg"
    path.write_text("\n".join(parts), encoding="utf-8")
    return path


def main() -> None:
    """Считает круг и печатает циклы; по флагу пишет рисунок."""
    rows = load()
    cx, cy, radius = fit_circle(rows)
    angles(rows, cx, cy)
    print(f"центр: ({cx:.0f}, {cy:.0f}), R={radius:.0f} px, точек {len(rows)}")
    for cycle in range(1, 5):
        start, end = cycle_span(rows, cycle)
        print(f"цикл {cycle}: {start:.1f}–{end:.1f}°")
    import sys
    if "--write" in sys.argv:
        path = figure(rows, cx, cy)
        print("рисунок:", path)


if __name__ == "__main__":
    main()
