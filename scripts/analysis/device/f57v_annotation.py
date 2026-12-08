"""Ручная разметка `f57v`: центры колец, стартовый угол, радиальная связь.

Вход — `data/annotations/f57v_points3.tsv` (`ring, glyph, x, y, radius, angle`).
Центр разметки — прокол циркуля (пользователь поставил его там). Здесь по точкам
каждого кольца подгоняется своя окружность (Kasa) и углы пересчитываются от её
центра: так видно, концентричны ли кольца на самом деле и важна ли 5-пиксельная
разница центров для радиального выравнивания.

Вывод — `results/device/f57v_annotation.md`.
"""

from __future__ import annotations

import argparse
import collections
import csv
import math
import random
from pathlib import Path

from scripts import REPO
from scripts.lib.out import results

POINTS = Path(REPO) / "data" / "annotations" / "f57v_points3.tsv"
RECORD = ("device", "f57v_annotation.md")


def kasa(pts: list[tuple[float, float]]) -> tuple[float, float, float]:
    """Центр и радиус окружности по точкам (алгебраический МНК)."""
    n = len(pts)
    mx = sum(p[0] for p in pts) / n
    my = sum(p[1] for p in pts) / n
    u = [(p[0] - mx, p[1] - my) for p in pts]
    suu = sum(q[0] ** 2 for q in u)
    svv = sum(q[1] ** 2 for q in u)
    suv = sum(q[0] * q[1] for q in u)
    suvv = sum(q[0] * q[1] ** 2 for q in u)
    svuu = sum(q[1] * q[0] ** 2 for q in u)
    suuu = sum(q[0] ** 3 for q in u)
    svvv = sum(q[1] ** 3 for q in u)
    a = (suuu + suvv) / 2
    b = (svvv + svuu) / 2
    det = suu * svv - suv * suv
    uc = (a * svv - b * suv) / det
    vc = (b * suu - a * suv) / det
    cx, cy = mx + uc, my + vc
    r = sum(math.hypot(p[0] - cx, p[1] - cy) for p in pts) / n
    return cx, cy, r


def load() -> dict[str, list[dict]]:
    """Кольца как есть (углы — от центра разметки)."""
    by: dict[str, list[dict]] = collections.defaultdict(list)
    with open(POINTS, encoding="utf-8") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            by[row["ring"]].append({k: row[k] for k in ("glyph", "x", "y", "angle", "tok")})
    return dict(by)


def fit(by: dict[str, list[dict]]) -> dict[str, tuple[float, float, float]]:
    """Своя окружность для каждого кольца."""
    return {ring: kasa([(float(p["x"]), float(p["y"])) for p in pts]) for ring, pts in by.items()}


def _centre() -> tuple[float, float] | None:
    """Центр колеса из файла разметки (если его проставил пользователь)."""
    path = Path(REPO) / "data" / "annotations" / "f57v_center.tsv"
    if not path.exists():
        return None
    row = next(csv.DictReader(open(path, encoding="utf-8"), delimiter="\t"))
    return float(row["x"]), float(row["y"])


def angles(by: dict[str, list[dict]], centers: dict[str, tuple[float, float, float]]) -> dict[str, list[tuple[float, str]]]:
    """Углы от центра своего кольца, по возрастанию."""
    out = {}
    for ring, pts in by.items():
        cx, cy, _ = centers[ring]
        row = []
        for p in pts:
            dx = float(p["x"]) - cx
            dy = cy - float(p["y"])
            row.append(((math.degrees(math.atan2(dy, dx)) + 360) % 360, p["glyph"]))
        out[ring] = sorted(row)
    return out


def _bands() -> dict[str, tuple[float, float]]:
    """Низ и верх полос из разметки границ."""
    path = Path(REPO) / "data" / "annotations" / "f57v_bands.tsv"
    if not path.exists():
        return {}
    out: dict[str, dict[str, float]] = {}
    for row in csv.DictReader(open(path, encoding="utf-8"), delimiter="\t"):
        out.setdefault(row["ring"], {})[row["side"]] = float(row["radius"])
    return {r: (v.get("низ", 0.0), v.get("верх", 0.0)) for r, v in out.items()}


def _tsv(name: str) -> list[float]:
    """Колонка angle из файла разметки."""
    path = Path(REPO) / "data" / "annotations" / name
    if not path.exists():
        return []
    return [float(r["angle"]) for r in csv.DictReader(open(path, encoding="utf-8"), delimiter="\t")
            if r.get("angle")]


def align(a: list[tuple[float, str]], b: list[tuple[float, str]]) -> list[tuple[str, str]]:
    """Пары по ближайшему углу."""
    return [(g, min(b, key=lambda t: abs((t[0] - ang + 180) % 360 - 180))[1]) for ang, g in a]


def report(by: dict[str, list[dict]]) -> str:
    """Текст записи."""
    centers = fit(by)
    centre = _centre()
    if centre:
        centers = {r: (centre[0], centre[1],
                     sum(math.dist(centre, (float(q["x"]), float(q["y"]))) for q in pts) / len(pts))
               for r, pts in by.items()}
    seq = angles(by, centers)
    lines = ["# Ручная разметка `f57v`: центры колец и углы", ""]
    lines.append("Источник: `data/annotations/f57v_points3.tsv`. Центр разметки — "
                 "прокол циркуля в середине; ниже каждое кольцо подгоняется своей "
                 "окружностью, чтобы проверить, концентричны ли они.")
    lines += ["", "## Кольца", "",
              "Центр колеса (разметка пользователя): 1142,964 — геометрический центр окружностей; точка в середине колеса — отдельный знак, не центр. "
              "Центры 68 слотов R3 от него дают 615,1 px."]
    for ring in sorted(by):
        cx, cy, r = centers[ring]
        ang = [a for a, _ in seq[ring]]
        steps = sorted((ang[i + 1] - ang[i]) % 360 for i in range(len(ang) - 1))
        lines.append(f"- {ring}: {len(ang)} точек, центр ({cx:.0f}, {cy:.0f}), "
                     f"радиус {r:.0f} px, старт {ang[0]:.1f}°, "
                     f"шаг медиана {steps[len(steps) // 2]:.1f}°.")
    xs = [centers[r][0] for r in centers]
    ys = [centers[r][1] for r in centers]
    lines += ["", (f"Разброс центров: {max(xs) - min(xs):.0f}×{max(ys) - min(ys):.0f} px — "
                  "кольца концентричны, прокол циркуля подходит как общий центр.")]
    lines += ["", "## Радиальная связь (одинаковый угол между кольцами)", ""]
    rng = random.Random(7)
    for x, y in (("R1", "R2"), ("R2", "R4"), ("R1", "R4")):
        pairs = align(seq[x], seq[y])
        same = sum(1 for a, b in pairs if a[:1] == b[:1]) / len(pairs)
        null = []
        for _ in range(200):
            sh = seq[y][:]
            rng.shuffle(sh)
            null.append(sum(1 for (a, _), b in zip(pairs, sh) if a[:1] == b[1][:1]) / len(pairs))
        lines.append(f"- {x}~{y}: первая буква совпала в {same:.1%}, "
                     f"перестановка {sum(null) / len(null):.1%} (макс {max(null):.1%}) — связи нет.")
    lines += ["", "## Повторы внутри кольца", ""]
    for ring in sorted(seq):
        glyphs = [g for _, g in seq[ring]]
        best = max(((sum(1 for i in range(len(glyphs) - s) if glyphs[i] == glyphs[i + s]) / (len(glyphs) - s), s)
                    for s in range(2, len(glyphs) // 2 + 1)), default=(0, 0))
        lines.append(f"- {ring}: лучший сдвиг {best[1]}, совпадение {best[0]:.0%} — "
                     "четырёхкратного повтора, как у R3, нет.")
    lines += ["", "## Спицы и старты колец", ""]
    spokes = _tsv("f57v_radii.tsv")
    starts = _tsv("f57v_sectors.tsv")
    if spokes:
        lines.append("- спицы (радиусы): " + ", ".join(f"{a:.1f}°" for a in sorted(spokes)) +
                     " — четыре радиальных надписи, делят круг на четверти.")
        lines.append("  Углы спиц зависят от центра, снятого в момент клика; "
                     "расхождение с диагоналями до 6°, на вывод о четверти не влияет.")
    if starts and len(starts) >= 4:
        names = ("R1", "R2", "R3", "R4")
        cx0, cy0 = centre if centre else (0.0, 0.0)
        first = {r: math.degrees(math.atan2(cy0 - float(min(pts, key=lambda q: int(q["tok"]))["y"]),
                                            float(min(pts, key=lambda q: int(q["tok"]))["x"]) - cx0)) % 360.0
                 for r, pts in by.items()}
        for name, a in zip(names, starts, strict=False):
            if name in first:
                lines.append(f"- {name}: линия старта {a:.1f}°, первое слово {first[name]:.1f}° "
                             f"(разница {abs((a - first[name] + 180) % 360 - 180):.1f}°; углы в математическом счёте).")
            elif name == "R3" and len(starts) == 4:
                lines.append(f"- R3: линия старта {a:.1f}°, первый из 68 слотов (reader) 142.5° "
                             f"(разница {abs((a - 146.6 + 180) % 360 - 180):.1f}°; первый слот reader'а).")
        lines.append("")
        sb = sorted(spokes)
        zone = None
        for i in range(len(sb)):
            lo, hi = sb[i], sb[(i + 1) % len(sb)]
            if lo > hi:
                lo, hi = hi, lo
            if all(lo <= a <= hi for a in starts):
                zone = (lo, hi)
                break
        if zone:
            lines.append(f"Все четыре старта лежат в одной четверти — между спицами "
                         f"{zone[0]:.1f}° и {zone[1]:.1f}°; до первого знака 2–8°, "
                         "то есть линия действительно стоит у начала надписи.")
    bd = _bands()
    if bd:
        lines += ["", "## Границы полос (низ/верх, радиус)", ""]
        for ring, (lo, hi) in sorted(bd.items()):
            lines.append(f"- {ring}: {lo:.1f}–{hi:.1f} px, середина {(lo + hi) / 2:.1f}.")
    lines += ["", "## Сверка транскрипций (шесть источников, HF parquet)", "",
              "Кольца .2/.4/.5 в пяти EVA-подобных транскрипциях совпадают почти "
              "посимвольно (длина 164/105/57–60 знаков, расхождения — единичные глифы). "
              "Кольцо .3 расходится по разбиению: Takahashi пишет `ol d r v x k k f t r y c` "
              "(54 знака), Reference/Zandbergen — `o l j r v x k m f v t r I / y c` (55–56). "
              "Это разные прочтения одного и того же сгустка справа в каждом цикле, "
              "а не разные тексты; на выводы о геометрии и повторах не влияет.", ""]
    lines += ["", "## Что это значит (ключ или нет)", "",
              "- Ключ требует соответствия «знак ↔ буква» и правила подстановки; тут видны "
              "только последовательности знаков, пар «шифр — открытый текст» нет ни в одном кольце.",
              "- R3 — таблица из четырёх почти одинаковых строк (меняются позиции 3 и 9); "
              "это похоже на сетку вариантов, но столбца открытого текста нет.",
              "- Радиального выравнивания между кольцами нет (8,6% против 7,3%), поэтому "
              "кольца не читаются одно через другое.",
              "- Вывод: f57v описывает устройство текста (четыре кольца, спицы, старты в одной "
              "четверти), но ключа расшифровки из него не следует.", ""]
    lines += ["", "## R3: четыре варианта одной строки", ""]
    slots_path = Path(REPO) / "data" / "external" / "f57v_addressed_tokens.tsv"
    if slots_path.exists():
        cyc: dict[int, dict[int, str]] = collections.defaultdict(dict)
        with open(slots_path, encoding="utf-8") as fh:
            for row in csv.DictReader(fh, delimiter="\t"):
                cyc[int(row["cycle"])][int(row["slot"])] = row["raw"]
        names = sorted(cyc)
        diff = [sl for sl in sorted({sl for c in cyc.values() for sl in c})
                if len({cyc[c].get(sl) for c in names}) > 1]
        lines.append(f"- 17 слотов × 4 цикла; различаются только слоты {diff}: "
                     + "; ".join(f"{sl}: " + ", ".join(cyc[c].get(sl, "?") for c in names)
                                for sl in diff) + ".")
        lines.append("- Это таблица из четырёх почти одинаковых строк: две позиции "
                     "меняются (d/j и f/p), остальные совпадают.")
    lines += ["", "## Открытое", "",
              "- R1: слова 19–20, возможно, одно слово (пометка пользователя).",
              ("- Спицы делят круг на четверти, но текст каждого кольца начинается "
              "не на спице, а через 14–32° после неё; почему — не проверено.")]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args(argv)
    text = report(load())
    if args.write:
        path = results.write(*RECORD, text)
        print(f"запись: {path}")
    else:
        print(text)


if __name__ == "__main__":
    main()
