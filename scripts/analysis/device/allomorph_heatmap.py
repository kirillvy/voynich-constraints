"""Heatmap таблицы «класс стема × хвост» (1–2 буквы), с сортировкой.

Строки сгруппированы по самому частому хвосту (внутри — по массе),
столбцы — по суммарной частоте. Цвет — доля в строке (лог-шкала).

Запуск: ./run -m scripts.analysis.device.allomorph_heatmap --write
"""
import math
import pathlib

import numpy as np

TABLE = pathlib.Path("results/device/allomorph/class_x_tail_all_wide.tsv")
OUT = pathlib.Path("results/figures")
PALETTE = ["#f7f7fa", "#e6e6f0", "#cfcfe3", "#b3b3d4", "#9292c2", "#6f6fae", "#4b4b97", "#2a2a7d", "#0b0b5e"]


def color(v: float) -> str:
    v = max(0.0, min(1.0, v))
    if v < 0.004:
        return PALETTE[0]
    v = math.log1p(9.0 * v) / math.log(10.0)
    return PALETTE[round(v * (len(PALETTE) - 1))]


def load(path):
    lines = path.read_text().splitlines()
    head = lines[0].split("\t")
    tails, classes = head[1:-1], []
    rows = []
    for line in lines[1:]:
        cells = line.split("\t")
        rows.append(cells)
        classes.append(cells[0])
    m = np.array([[int(c) if c else 0 for c in r[1:-1]] for r in rows], dtype=float)
    return classes, tails, m


def main(argv=None) -> int:
    classes, tails, m = load(TABLE)
    if len(classes) > 40:
        keep = np.argsort(-m.sum(axis=1))[:40]
        classes = [classes[i] for i in keep]
        m = m[keep]
    cols = np.argsort(-m.sum(axis=0))
    # строки группируются по своему главному хвосту, чтобы одинаковые классы шли рядом
    hot = np.array([int(cols.tolist().index(i)) for i in np.argmax(m[:, cols], axis=1)])
    rows = np.lexsort((-m.sum(axis=1), hot))
    m, classes = m[rows][:, cols], [classes[i] for i in rows]
    tails = [tails[i] for i in cols]

    share = m / np.maximum(m.sum(axis=1, keepdims=True), 1)
    cw, ch = 34, 26
    left, top = 96, 96
    w, h = left + cw * len(tails) + 40, top + ch * len(classes) + 60
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        (
            '<text x="24" y="28" font-family="Helvetica" font-size="19" font-weight="bold">'
            "Алломорфы: класс стема × хвост</text>"
        ),
        (
            '<text x="24" y="48" font-family="Helvetica" font-size="12" fill="#666">'
            "цвет — доля хвоста в строке (лог); строки сгруппированы по главному хвосту</text>"
        ),
    ]
    for j, t in enumerate(tails):
        out.append(f'<text x="{left + j * cw + cw / 2}" y="{top - 8}" font-size="10" '
                   f'text-anchor="end" transform="rotate(-60 {left + j * cw + cw / 2} {top - 8})">{t}</text>')
    for i, c in enumerate(classes):
        out.append(f'<text x="{left - 8}" y="{top + i * ch + ch * 0.7}" font-size="11" text-anchor="end">{c}</text>')
    for i in range(len(classes)):
        for j in range(len(tails)):
            v = share[i][j]
            if v <= 0:
                continue
            out.append(f'<rect x="{left + j * cw}" y="{top + i * ch}" width="{cw - 2}" height="{ch - 2}" '
                       f'fill="{color(v)}"><title>{classes[i]} → {tails[j]}: {int(m[i][j])}</title></rect>')
    out.append("</svg>")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "allomorph_heatmap.svg").write_text("\n".join(out))
    print(f"класcов {len(classes)}, хвостов {len(tails)}, hottest:",
          ", ".join(f"{classes[i]}→{tails[j]} {int(m[i][j])}"
                    for i, j in sorted(((i, j) for i in range(len(classes)) for j in range(len(tails))),
                                       key=lambda ij: -m[ij])[:6]))
    print("схема:", OUT / "allomorph_heatmap.svg")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
