"""Heatmaps таблицы «класс стема × хвост» — все три версии.

Строит три рисунка: хвосты в одну букву, в две и общий (1–2). Строки
сгруппированы по главному хвосту (внутри — по массе), столбцы — по частоте.
Справа — масса строки в лог-шкале: видно, насколько быстро падают классы.

Запуск: ./run -m scripts.analysis.device.allomorph_heatmap --write
"""
import math
import pathlib

import numpy as np

DEV = pathlib.Path("results").joinpath("device", "allomorph")
TABLES = {
    "one": (DEV / "class_x_tail_wide.tsv", "однобуквенные хвосты"),
    "two": (DEV / "class_x_tail2_wide.tsv", "двухбуквенные хвосты"),
    "all": (DEV / "class_x_tail_all_wide.tsv", "хвосты 1–2 буквы"),
}
OUT = pathlib.Path("results").joinpath("figures")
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
    tails, classes, rows = head[1:-1], [], []
    for line in lines[1:]:
        cells = line.split("\t")
        rows.append(cells)
        classes.append(cells[0])
    m = np.array([[int(c) if c else 0 for c in r[1:-1]] for r in rows], dtype=float)
    return classes, tails, m


def draw(classes, tails, m, title, path):
    keep = [i for i in range(len(classes)) if m[i].sum() > 0]
    classes = [classes[i] for i in keep]
    m = m[keep]
    cols = np.argsort(-m.sum(axis=0))
    hot = np.array([int(cols.tolist().index(i)) for i in np.argmax(m[:, cols], axis=1)])
    rows = np.lexsort((-m.sum(axis=1), hot))
    m, classes = m[rows][:, cols], [classes[i] for i in rows]
    tails = [tails[i] for i in cols]
    share = m / np.maximum(m.sum(axis=1, keepdims=True), 1)

    cw, ch, left, top, pad = 26, 26, 96, 104, 150
    w, h = left + cw * len(tails) + pad + 40, top + ch * len(classes) + 50
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        (f'<text x="24" y="28" font-family="Helvetica" font-size="19" font-weight="bold">{title}</text>'),
        ('<text x="24" y="48" font-family="Helvetica" font-size="12" fill="#666">'
         "цвет — доля хвоста в строке (лог); строки — по главному хвосту; справа — масса строки (лог)</text>"),
        (f'<rect x="{left}" y="60" width="14" height="12" fill="#eeeeee"/>'
         f'<text x="{left + 20}" y="70" font-size="10" fill="#555">0</text>'
         f'<rect x="{left + 70}" y="60" width="14" height="12" fill="#c9c9e0"/>'
         f'<text x="{left + 90}" y="70" font-size="10" fill="#555">1 — встретился один раз</text>'),
    ]
    for j, t in enumerate(tails):
        out.append(f'<text x="{left + j * cw + cw / 2}" y="{top - 12}" font-size="10" '
                   f'text-anchor="end" transform="rotate(-60 {left + j * cw + cw / 2} {top - 12})">{t}</text>')
    for i, c in enumerate(classes):
        y = top + i * ch + ch * 0.72
        out.append(f'<text x="{left - 8}" y="{y}" font-size="11" text-anchor="end">{c}</text>')
        mass = m[i].sum()
        bar = 0 if mass <= 0 else min(1.0, math.log10(1 + mass) / math.log10(1 + m.max()))
        out.append(f'<rect x="{left + cw * len(tails) + 16}" y="{top + i * ch + 4}" '
                   f'width="{max(1.5, bar * 100):.1f}" height="{ch - 8}" fill="#6f6fae" opacity="0.65"/>')
        out.append(f'<text x="{left + cw * len(tails) + 122}" y="{y}" font-size="9" fill="#666">{int(mass)}</text>')
    for i in range(len(classes)):
        for j in range(len(tails)):
            cnt = m[i][j]
            fill = "#eeeeee" if cnt == 0 else "#c9c9e0" if cnt == 1 else color(share[i][j])
            out.append(f'<rect x="{left + j * cw}" y="{top + i * ch}" width="{cw - 2}" height="{ch - 2}" '
                       f'fill="{fill}"><title>{classes[i]} → {tails[j]}: {int(cnt)}</title></rect>')
    out.append("</svg>")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(out))
    top5 = sorted(range(len(classes)), key=lambda i: -m[i].sum())[:5]
    print(f"{path.name}: классов {len(classes)}, хвостов {len(tails)}, топ:",
          ", ".join(f"{classes[i]} {int(m[i].sum())}" for i in top5))


def main(argv=None) -> int:
    for key, (table, label) in TABLES.items():
        classes, tails, m = load(pathlib.Path(table))
        draw(classes, tails, m, f"Алломорфы: класс стема × хвост — {label}",
             OUT / f"allomorph_heatmap_{key}.svg")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
