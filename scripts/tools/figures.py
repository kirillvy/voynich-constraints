"""Рисунок устройства для README: список → колесо → табличка → очередь.

Запуск из корня: ./run -m scripts.tools.figures
Пишет docs/figures/device.svg и docs/figures/device.png (PNG — через headless Chrome,
если он есть; иначе через qlmanage).
"""

import shutil
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

TEXTS = {
    "ru": {
        "title": "Устройство: список → колесо → табличка → очередь",
        "titles": ["Список", "Колесо", "Табличка", "Очередь"],
        "body": [
            [("7 045 названий", 30, True),
             ("daiin · chol · qokeedy", 28, False),
             ("частота каждого — из рукописи", 26, False)],
            [("разбивает имя на слоги", 26, False),
             ("qo|k|ee|dy → qokeedy", 28, True),
             ("хвост зависит от гласной", 26, False)],
            [("P(первый глиф | последний)", 26, True),
             ("y → q 0,28 · y → o 0,19", 28, False),
             ("строки — последний глиф", 26, False)],
            [("C = 200 закрытых слов", 28, True),
             ("возврат r = 0,30", 26, False),
             ("мимо таблицы ε = 0,10", 26, False)],
        ],
        "arrows": ["разбить", "связать", "вернуть"],
        "foot": ["Длина строки — из ширины абзаца, а не из общего распределения; share = 0,35.",
                 "Восемь чисел рукописи воспроизводятся с ошибкой около 1,2% —",
                 "только если список и табличка взяты из самой рукописи.",
                 "Из чужого текста та же машина даёт обычную прозу: средняя ошибка 37–44%."],
    },
    "en": {
        "title": "The device: list → wheel → table → queue",
        "titles": ["List", "Wheel", "Table", "Queue"],
        "body": [
            [("7,045 names", 30, True),
             ("daiin · chol · qokeedy", 28, False),
             ("frequency — from the manuscript", 26, False)],
            [("splits a name into syllables", 26, False),
             ("qo|k|ee|dy → qokeedy", 28, True),
             ("the tail depends on the vowel", 26, False)],
            [("P(first glyph | last)", 26, True),
             ("y → q 0.28 · y → o 0.19", 28, False),
             ("rows — the last glyph", 26, False)],
            [("C = 200 closed words", 28, True),
             ("return r = 0.30", 26, False),
             ("past the table ε = 0.10", 26, False)],
        ],
        "arrows": ["split", "link", "return"],
        "foot": ["Line length comes from the paragraph width, not from a common distribution; share = 0.35.",
                 "The eight manuscript numbers are reproduced with an error of about 1.2% —",
                 "only if the list and the table are taken from the manuscript itself.",
                 "From a foreign text the same machine produces ordinary prose: mean error 37–44%."],
    },
}

W, H = 2400, 880
BG = "#f7f0e3"
INK = "#3c2d1e"
ACCENT = "#966e46"
FILL = "#eee1cb"

BOX_W, BOX_H, BOX_Y = 470, 300, 190
XS = [70, 660, 1250, 1840]


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text(x, y, s, size, bold=False, fill=INK):
    weight = "bold" if bold else "normal"
    return (f'<text x="{x}" y="{y}" font-family="Times New Roman, Georgia, serif" '
            f'font-size="{size}" font-weight="{weight}" fill="{fill}">{esc(s)}</text>')


def box(x, y, w, h):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="18" '
            f'fill="{FILL}" stroke="{ACCENT}" stroke-width="3"/>')


def arrow(x0, x1, y):
    return (f'<line x1="{x0}" y1="{y}" x2="{x1 - 16}" y2="{y}" stroke="{ACCENT}" '
            f'stroke-width="4"/>'
            f'<polygon points="{x1},{y} {x1 - 20},{y - 10} {x1 - 20},{y + 10}" fill="{ACCENT}"/>')


def main(lang="ru") -> Path:
    spec = TEXTS[lang]
    suffix = "" if lang == "ru" else f".{lang}"
    out = REPO / "docs" / "figures"
    out.mkdir(parents=True, exist_ok=True)
    svg = out / f"device{suffix}.svg"
    png = out / f"device{suffix}.png"

    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
             f'<rect width="{W}" height="{H}" fill="{BG}"/>',
             text(70, 100, spec["title"], 52, bold=True)]

    for x, title, rows in zip(XS, spec["titles"], spec["body"]):
        parts.append(box(x, BOX_Y, BOX_W, BOX_H))
        parts.append(text(x + 28, BOX_Y + 62, title, 38, bold=True))
        for i, (s, size, bold) in enumerate(rows):
            parts.append(text(x + 28, BOX_Y + 130 + i * 58, s, size, bold=bold))

    for x, lab in zip(XS[:-1], spec["arrows"]):
        mid = x + BOX_W + 55
        parts.append(arrow(x + BOX_W + 12, mid + 40, BOX_Y + BOX_H // 2 + 20))
        parts.append(text(mid - 40, BOX_Y + BOX_H // 2 - 6, lab, 24, fill=ACCENT))

    parts.append(f'<line x1="70" y1="590" x2="2330" y2="590" stroke="{ACCENT}" stroke-width="2"/>')
    for i, s in enumerate(spec["foot"]):
        parts.append(text(70, 650 + i * 62, s, 30))
    parts.append("</svg>")

    svg.write_text("\n".join(parts) + "\n")
    rasterize(svg, png)
    return png


def rasterize(svg: Path, png: Path) -> None:
    chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    if Path(chrome).exists():
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-sandbox",
                        "--hide-scrollbars", "--user-data-dir=/tmp/chrome-voynich-fig",
                        f"--screenshot={png}", f"--window-size={W},{H}",
                        "--default-background-color=00000000", svg.as_uri()],
                       check=False, capture_output=True)
        if png.exists() and png.stat().st_size > 0:
            return
    ql = shutil.which("qlmanage")
    if ql:
        subprocess.run([ql, "-t", "-s", str(W), "-o", str(png.parent), str(svg)],
                       check=True, capture_output=True)
        produced = png.parent / (svg.name + ".png")
        if produced.exists():
            produced.replace(png)
        return
    raise SystemExit("нет ни Chrome, ни qlmanage — PNG не собрать")


if __name__ == "__main__":
    import sys
    print(main(sys.argv[1] if len(sys.argv) > 1 else "ru"))
