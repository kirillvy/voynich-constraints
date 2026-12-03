"""Чем приватные слова раздела отличаются от общего ядра?

Группы по числу разделов-носителей: 1 (приватное), 8 (ядро), 2–7 (мост).
Для вхождений считаем: длину, частоту, позицию (начало/конец строки,
начало абзаца), начало на o/q и конец на dy/m.

Запуск: ./run -m scripts.analysis.text.core_vs_private
"""
import collections
import json

from scripts.lib.out import corpus as C, results as R

NAME = "core_vs_private"


def main():
    rows = []
    vocab = collections.defaultdict(set)
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        sec = r.get("section") or "?"
        toks = [w for w in ("".join(c for c in s.lower() if "a" <= c <= "z")
                            for s in (r.get("text_clean") or "").split(".")) if len(w) >= 2]
        for w in toks:
            vocab[sec].add(w)
        rows.append((r, toks))
    carrier = {}
    for w in set().union(*vocab.values()):
        carrier[w] = sum(1 for s in vocab if w in vocab[s])

    groups = {"приватные": 1, "ядро": 8, "мостики": None}
    agg = {g: dict(n=0, ln=0, first=0, last=0, p0=0, o=0, q=0,
                   dy=0, m=0, paras=collections.Counter())
           for g in groups}
    for r, toks in rows:
        for i, w in enumerate(toks):
            c = carrier.get(w, 0)
            g = ("приватные" if c == 1 else "ядро" if c == 8
                 else "мостики" if 2 <= c <= 7 else None)
            if not g:
                continue
            a = agg[g]
            a["n"] += 1
            a["ln"] += len(w)
            a["first"] += i == 0
            a["last"] += i == len(toks) - 1
            a["p0"] += i == 0 and r.get("locus_type") in ("@P", "@P0")
            a["o"] += w.startswith("o")
            a["q"] += w.startswith("q")
            a["dy"] += w.endswith("dy")
            a["m"] += w.endswith("m")
    md = ["# Приватные слова против ядра", "",
          "| | приватные (1 раздел) | мостики (2–7) | ядро (8) |",
          "|---|---|---|---|"]
    for key, label, fmt in [("n", "вхождений", "{:.0f}"),
                            ("ln", "длина", "{:.2f}"),
                            ("first", "в начале строки", "{:.1f}%"),
                            ("last", "в конце строки", "{:.1f}%"),
                            ("p0", "первое слово абзаца", "{:.1f}%"),
                            ("o", "начинается на o", "{:.1f}%"),
                            ("q", "начинается на q", "{:.1f}%"),
                            ("dy", "кончается на dy", "{:.1f}%"),
                            ("m", "кончается на m", "{:.1f}%")]:
        cells = []
        for g in ("приватные", "мостики", "ядро"):
            a = agg[g]
            v = a[key] if key == "n" else (
                a["ln"] / a["n"] if key == "ln" else 100 * a[key] / a["n"])
            cells.append(fmt.format(v))
        md.append(f"| {label} | " + " | ".join(cells) + " |")
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
