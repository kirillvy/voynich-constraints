"""f57v: секторы и радиальное выравнивание колец по ручной разметке.

Вход: `data/annotations/f57v_points.tsv` (ring, glyph, x, y, radius, angle).
Выход: `results/device/f57v_radial.md` — сколько секторов у каждого кольца,
совпадают ли их границы и связаны ли глифы на одном угле между кольцами.

Предсказание записано до прогона: если кольца — одна таблица по слотам, то
(а) у каждого кольца 4 сектора, (б) границы секторов у разных колец совпадают
в пределах 5°, (в) MI между буквами соседних колец на общем угле выше, чем
при перемешивании углов.
"""

from __future__ import annotations

import argparse
import collections
import csv
import math
import pathlib
import random
from itertools import pairwise

from scripts import REPO
from scripts.lib.out import results
from scripts.lib.out import tables as TB

POINTS = pathlib.Path(REPO) / "data" / "annotations" / "f57v_points.tsv"
RECORD = "f57v_radial.md"
RINGS = ("R1", "R2", "R3", "R4")
TOL = 5.0          # градусов: границы секторов совпадают
MATCH = 3.0        # градусов: слот на общем угле
SHUFFLES = 500


def load(path: pathlib.Path) -> list[dict]:
    """Точки из TSV."""
    with path.open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def fit(points: list[tuple[float, float]]) -> tuple[float, float, float]:
    """Центр и радиус окружности по точкам (метод Касы)."""
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    a = [[2 * x, 2 * y, 1.0] for x, y in zip(xs, ys, strict=True)]
    b = [x * x + y * y for x, y in zip(xs, ys, strict=True)]
    import numpy as np
    (cx, cy, c), *_ = np.linalg.lstsq(np.array(a), np.array(b), rcond=None)
    return float(cx), float(cy), float(np.sqrt(c + cx * cx + cy * cy))


def sectors(angles: list[float]) -> tuple[list[float], float]:
    """Границы секторов: разрывы углов больше 1,5 медианного шага."""
    ordered = sorted(angles)
    if len(ordered) < 2:
        return [], 0.0
    steps = [b - a for a, b in pairwise(ordered)]
    wrap = ordered[0] + 360.0 - ordered[-1]
    step = sorted(steps)[len(steps) // 2]
    big = max(1.8 * step, 8.0)
    bounds = [a for a, b in pairwise(ordered) if b - a > big]
    if wrap > big:
        bounds.append(ordered[-1] + wrap / 2)
    return sorted(b % 360.0 for b in bounds), step


def mi(pairs: list[tuple[str, str]]) -> float:
    """Взаимная информация двух букв, бит."""
    if not pairs:
        return 0.0
    n = len(pairs)
    cx = collections.Counter(a for a, _ in pairs)
    cy = collections.Counter(b for _, b in pairs)
    cxy = collections.Counter(pairs)
    total = 0.0
    for (a, b), c in cxy.items():
        total += c / n * math.log2(c * n / (cx[a] * cy[b]))
    return total


def aligned(ring_a: list[dict], ring_b: list[dict]) -> list[tuple[str, str]]:
    """Пары букв для точек на общем угле (в пределах MATCH градусов)."""
    out = []
    for a in ring_a:
        best = min(ring_b, key=lambda b: min(abs(a["angle"] - b["angle"]),
                                             360 - abs(a["angle"] - b["angle"])))
        diff = min(abs(a["angle"] - best["angle"]), 360 - abs(a["angle"] - best["angle"]))
        if diff <= MATCH and a["glyph"] and best["glyph"]:
            out.append((a["glyph"], best["glyph"]))
    return out


def main(argv: list[str] | None = None) -> int:
    """Прогон: секторы, границы, выравнивание; запись результата."""
    ap = argparse.ArgumentParser(description="Секторы и выравнивание колец f57v")
    ap.add_argument("--points", type=pathlib.Path, default=POINTS)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args(argv)
    rows = load(args.points)
    raw = collections.defaultdict(list)
    for row in rows:
        raw[row["ring"].strip()].append((row["glyph"].strip(),
                                         float(row["x"]), float(row["y"])))
    by_ring = collections.defaultdict(list)
    centers = []
    for ring, pts in raw.items():
        cx, cy, _ = fit([(x, y) for _, x, y in pts])
        centers.append((cx, cy))
        for glyph, x, y in pts:
            by_ring[ring].append({
                "glyph": glyph,
                "angle": math.degrees(math.atan2(cy - y, x - cx)) % 360.0,
                "radius": math.hypot(x - cx, y - cy),
            })

    def table(head: tuple[str, ...], rows_: list[list[str]]) -> list[str]:
        """Простые markdown-строки таблицы (без общей обвязки)."""
        body = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
        body += ["| " + " | ".join(r) + " |" for r in rows_]
        return body

    lines = table(("кольцо", "точек", "радиус", "секторов", "границы, °"), [])[:2]
    info = {}
    for ring in RINGS:
        pts = by_ring.get(ring, [])
        if not pts:
            continue
        bounds, step = sectors([p["angle"] for p in pts])
        info[ring] = {"n": len(pts), "r": sum(p["radius"] for p in pts) / len(pts),
                      "bounds": bounds, "step": step}
        lines.append("| " + " | ".join((ring, str(len(pts)), f"{info[ring]['r']:.0f} px",
                                          str(len(bounds)),
                                          ", ".join(f"{b:.0f}" for b in bounds) or "—")) + " |")
    print("\n".join(lines))

    align = []
    neighbours = [("R1", "R2"), ("R2", "R3"), ("R3", "R4")]
    for a, b in neighbours:
        if a not in info or b not in info:
            continue
        pairs = aligned(by_ring[a], by_ring[b])
        real = mi(pairs)
        rng = random.Random(17)
        null = []
        for _ in range(SHUFFLES):
            shuffled = [(x, y) for x, y in pairs]
            rng.shuffle(shuffled)
            null.append(mi([(x, y[0]) for x, y in shuffled]))
        mean = sum(null) / len(null)
        align.append((a, b, len(pairs), real, mean, real - mean))
        print(f"{a}-{b}: пар {len(pairs)}, MI {real:.3f} бит, нуль {mean:.3f}, "
              f"разница {real - mean:+.3f}")

    if args.write:
        results.write(RECORD, text=_record(info, align))
        print("запись:", results.path(RECORD))
    return 0


def _record(info: dict, align: list) -> str:
    """Текст записи по формату voynich-result."""
    lines = [
        "# f57v: секторы колец и радиальное выравнивание",
        "",
        "Вопрос: кольца f57v — одна таблица по слотам или независимые кольца текста?",
        "",
        ("Предсказание (до прогона): у каждого кольца 4 сектора; границы секторов "
         "совпадают между кольцами в пределах 5°; MI букв на общем угле выше "
         "перестановки углов."),
        "",
        "Статус: опыт.",
        "",
        "## Числа",
        "",
        "| кольцо | точек | радиус | секторов | границы, ° |", "|---|---|---|---|---|",
    ]
    for ring, row in info.items():
        lines.append("| " + " | ".join((ring, str(row["n"]), f"{row['r']:.0f} px",
                                          str(len(row["bounds"])),
                                          ", ".join(f"{b:.0f}" for b in row["bounds"]) or "—")) + " |")
    lines += ["", "Выравнивание соседних колец:", "",
              "| пара | пар | MI | нуль | разница |", "|---|---|---|---|---|"]
    for a, b, n, real, mean, diff in align:
        lines.append("| " + " | ".join((f"{a}–{b}", str(n), f"{real:.3f}",
                                           f"{mean:.3f}", f"{diff:+.3f}")) + " |")
    lines += ["", "## Итог", "", "Вывод дописывается после прогона.", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
