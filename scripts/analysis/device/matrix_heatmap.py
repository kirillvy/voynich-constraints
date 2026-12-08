"""Тепловая карта переходов слогов: кластеры в матрице `inner.tsv`.

Строки и столбцы упорядочиваются кластеризацией (средняя связь по косинусу
профилей «что идёт после слога», включая конец слова). Цель — увидеть не
отдельные пары, а блоки: открыватели, середина, закрыватели.

    ./run -m scripts.analysis.device.matrix_heatmap
    ./run -m scripts.analysis.device.matrix_heatmap --write

Пишет `results/figures/syllable_matrix.svg` и запись
`results/device/syllable_matrix.md`.
"""
from __future__ import annotations

import argparse
import csv
import math
import pathlib

import numpy as np

from scripts import REPO
from scripts.lib.out import device

PALETTE = [(13, 8, 135), (84, 2, 163), (177, 42, 144), (227, 89, 85),
           (249, 149, 64), (240, 249, 33)]


def _read(path: pathlib.Path) -> tuple[list[str], np.ndarray]:
    rows = list(csv.reader(path.open(encoding="utf-8"), delimiter="\t"))
    return rows[0][1:], np.array([list(map(int, r[1:])) for r in rows[1:]], dtype=float)


def load(subset: str = "") -> tuple[list[str], np.ndarray, np.ndarray, np.ndarray]:
    root = pathlib.Path(device.path("device/syllables")) / subset
    units, m = _read(root / "inner.tsv")
    start = {r[0]: int(r[1]) for r in csv.reader((root / "start.tsv").open(encoding="utf-8"), delimiter="\t") if r and r[0] != "unit"}
    starts = np.array([start.get(u, 0) for u in units], dtype=float)
    end_path = root / "end.tsv"
    end = ({r[0]: int(r[1]) for r in csv.reader(end_path.open(encoding="utf-8"), delimiter="\t")
            if r and r[0] != "unit"} if end_path.exists() else {})
    eow = np.array([end.get(u, 0) for u in units], dtype=float)
    return units, m, starts, eow


def profiles(m: np.ndarray, eow: np.ndarray) -> np.ndarray:
    p = m + 1e-9
    p = p / p.sum(axis=1, keepdims=True)
    return np.hstack([p, (eow / (eow + m.sum(axis=1) + 1e-9))[:, None]])


def cluster(p: np.ndarray, k: int | None = None) -> tuple[np.ndarray, np.ndarray, int]:
    n = len(p)
    norm = p / (np.linalg.norm(p, axis=1, keepdims=True) + 1e-12)
    d = 1 - norm @ norm.T
    np.fill_diagonal(d, np.inf)

    def merge(groups: dict[int, list[int]], until: int) -> list[float]:
        heights: list[float] = []
        while len(groups) > until:
            keys = list(groups)
            best, pair = np.inf, (0, 0)
            for i, a in enumerate(keys):
                for b in keys[i + 1:]:
                    dist = d[np.ix_(groups[a], groups[b])].mean()
                    if dist < best:
                        best, pair = dist, (a, b)
            a, b = pair
            heights.append(best)
            groups[a] = groups[a] + groups[b]
            del groups[b]
        return heights

    heights = merge({i: [i] for i in range(n)}, 1)
    h = np.array(heights)
    gaps = h[1:] - h[:-1]
    if k is None:
        k = len(gaps) - int(np.argmax(gaps)) if len(gaps) else 1
        k = max(2, min(k, 8))
    groups = {i: [i] for i in range(n)}
    merge(groups, k)
    order, labels = [], np.zeros(n, dtype=int)
    for c, g in enumerate(sorted(groups.values(), key=len, reverse=True)):
        for i in g:
            order.append(i)
            labels[i] = c
    return np.array(order), labels, k


def hot_order(m: np.ndarray) -> tuple[np.ndarray, np.ndarray, int]:
    """Строки — по самой частой следующей цели; столбцы — по суммарной частоте.

    Так на карте видны вертикальные блоки: «много слогов → один и тот же
    следующий слог».
    """
    n = len(m)
    top = m.argmax(axis=1)
    col_rank = np.argsort(-m.sum(axis=0))
    rank = {int(c): i for i, c in enumerate(col_rank)}
    rows = sorted(range(n), key=lambda i: (rank[int(top[i])], -m[i].sum(), top[i]))
    order = np.array(rows)
    labels = np.array([rank[int(top[i])] for i in rows])
    return order, labels, int(labels.max()) + 1


def corner_order(m: np.ndarray, eow: int | None = None) -> tuple[np.ndarray, np.ndarray, np.ndarray, int]:
    """Строки — блоками по главному переходу; столбец конца слова — последним.

    Строки группируются по самому частому не-концевому переходу (внутри
    группы — по массе), столбцы — по суммарной частоте. Концевой столбец
    не участвует в группировке, иначе почти все строки попали бы в одну группу.
    """
    sums = m.sum(axis=0)
    if eow is not None:
        others = [i for i in np.argsort(-sums) if i != eow]
        cols = np.array(others + [eow])
        main = np.argmax(m[:, others], axis=1)
        rank = {j: r for r, j in enumerate(others)}
        hot = np.array([rank[int(j)] for j in main])
    else:
        cols = np.argsort(-sums)
        hot = np.array([int(cols.tolist().index(i)) for i in np.argmax(m[:, cols], axis=1)])
    rows = np.lexsort((-m.sum(axis=1), hot))
    labels = np.zeros(len(m), dtype=int)
    return rows, cols, labels, 1


def color(v: float) -> str:
    v = max(0.0, min(1.0, v))
    if v < 0.005:
        return "#f7f7fa"                      # пыль: <0,5% в строке
    v = math.log1p(9.0 * v) / math.log(10.0)  # лог: видны и слабые переходы
    pos = v * (len(PALETTE) - 1)
    i = min(int(pos), len(PALETTE) - 2)
    t = pos - i
    c = [round(PALETTE[i][j] + (PALETTE[i + 1][j] - PALETTE[i][j]) * t) for j in range(3)]
    return f"#{c[0]:02x}{c[1]:02x}{c[2]:02x}"


def svg(units: list[str], m: np.ndarray, rows: np.ndarray, cols: np.ndarray,
        labels: np.ndarray, path: pathlib.Path) -> None:
    cell, pad_l, pad_t = 18, 170, 250
    n = len(units)
    size = n * cell
    p = m / (m.sum(axis=1, keepdims=True) + 1e-9)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{size + pad_l + 220}" height="{size + pad_t + 20}" font-family="sans-serif">',
             '<rect width="100%" height="100%" fill="#fff"/>',
             f'<text x="{pad_l}" y="24" font-size="15" font-weight="700">Переходы слогов: строки — слог, столбцы — следующий слог</text>',
             f'<text x="{pad_l}" y="42" font-size="10" fill="#555">столбцы — по частоте; строки — по главному хвосту; цвет — доля в строке</text>',
             f'<rect x="{pad_l}" y="52" width="14" height="10" fill="#eeeeee"/><text x="{pad_l + 20}" y="61" font-size="10" fill="#555">0 — переход невозможен</text>',
             f'<rect x="{pad_l + 200}" y="52" width="14" height="10" fill="#c9c9e0"/><text x="{pad_l + 220}" y="61" font-size="10" fill="#555">1 — переход встретился один раз</text>']
    for j, col in enumerate(cols):
        x = pad_l + j * cell
        parts.append(f'<text x="{x + 3}" y="{pad_t - 4}" font-size="12" transform="rotate(-70 {x + 3},{pad_t - 4})">{units[col]}</text>')
    for i, row in enumerate(rows):
        y = pad_t + i * cell
        parts.append(f'<text x="{pad_l - 10}" y="{y + 13}" font-size="12" text-anchor="end">{units[row]}</text>')
        parts.append(f'<rect x="{pad_l - 14}" y="{y}" width="6" height="{cell}" fill="{color(labels[row] / max(1, labels.max()) * 0.9 + 0.1)}"/>')
        for j, col in enumerate(cols):
            cnt = m[row, col]
            if cnt == 0:
                fill = "#eeeeee"
            elif cnt == 1:
                fill = "#c9c9e0"
            else:
                fill = color(p[row, col])
            parts.append(f'<rect x="{pad_l + j * cell}" y="{y}" width="{cell}" height="{cell}" fill="{fill}"/>')

    parts.append("</svg>")
    path.write_text("\n".join(parts), encoding="utf-8")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--subset", default="", help="merged — схлопнутый набор 64×64")
    ap.add_argument("--no-eow", action="store_true", help="не добавлять столбец конца слова")
    ap.add_argument("--min-count", type=int, default=1, help="отбросить переходы реже N раз")
    ap.add_argument("--foreign", default="", help="чужой корпус: medlat, dante, pliny…")
    ap.add_argument("--keep-empty", action="store_true", help="не убирать строки без переходов")
    args = ap.parse_args(argv)
    if args.foreign:
        from scripts.lib.out import corpora
        from scripts.lib.text import syllables as syll
        from scripts.mechanisms.generators import syllable_table as table

        words = corpora.load(args.foreign, 30000)
        tb = table.Tables(words)
        units = list(syll.learned_units())
        m = np.array([[tb.inner.get((a, b), 0) for b in units] for a in units], dtype=float)
        eow = np.array([tb.last.get(u, 0) for u in units], dtype=float)
    else:
        units, m, _starts, eow = load(args.subset)
    if args.min_count > 1:
        m = np.where(m >= args.min_count, m, 0)
    if not args.keep_empty:
        go = (m.sum(axis=1) > 0) & (m.sum(axis=0) > 0)
        units = [u for u, keep in zip(units, go) if keep]
        m = m[go][:, go]
        eow = np.asarray(eow)[go]
    if not args.no_eow:
        units = units + ["·"]             # · = конец слова
        m = np.hstack([m, eow[:, None]])
    eow_idx = None if args.no_eow else len(units) - 1
    rows, cols, labels, _k = corner_order(m, eow_idx)
    nnz = float((m > 0).mean())
    tot = m.sum()
    top3 = float(np.sort(m.sum(axis=0))[-3:].sum() / tot)
    print(f"слогов {len(units) if args.no_eow else len(units) - 1}"
          f"{'' if args.no_eow else ' (+ конец слова)'}, заполнено {nnz:.1%} ячеек, топ-3 столбца {top3:.0%}")
    hot = sorted(((m[i, j], units[i], units[j]) for i in range(m.shape[0]) for j in range(m.shape[1]) if m[i, j]), reverse=True)[:12]
    print("горячие:", ", ".join(f"{a}→{b} {v:.0f}" for v, a, b in hot))
    if args.write:
        name = ("syllable_matrix" + (f"_{args.foreign}" if args.foreign else "")
                + (f"_{args.subset}" if args.subset else "")
                + (f"_min{args.min_count}" if args.min_count > 1 else "") + ".svg")
        fig = pathlib.Path(REPO) / "results" / "figures" / name
        fig.parent.mkdir(parents=True, exist_ok=True)
        svg(units, m, rows, cols, labels, fig)
        print("схема:", fig.relative_to(REPO))


if __name__ == "__main__":
    main()
