"""Чем приватные слова раздела отличаются от общего ядра?

Два порога: строгий (1 раздел / 8) и мягкий (≤2 / ≥7). Для вхождений
считаем длину, позиции (края строки, начало абзаца), начало на o/q,
конец на dy/m, чтобы видеть, устойчив ли профиль слоёв.

Запуск: ./run -m scripts.analysis.text.lexicon.lexicon.core_vs_private
"""
import collections
import json

from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "core_vs_private"


def profile(rows, carrier, private_max, core_min):
    agg = {g: {"n": 0, "ln": 0, "first": 0, "last": 0, "p0": 0, "o": 0, "q": 0,
                   "dy": 0, "m": 0}
           for g in ("private", "bridge", "core")}
    for r, toks in rows:
        for i, w in enumerate(toks):
            c = carrier.get(w, 0)
            if c <= private_max:
                g = "private"
            elif c >= core_min:
                g = "core"
            elif 2 <= c <= 7:
                g = "bridge"
            else:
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
    return agg


def table(agg, title):
    md = [f"## {title}", "",
          "| | приватные | мостики | ядро |", "|---|---|---|---|"]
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
        for g in ("private", "bridge", "core"):
            a = agg[g]
            n = max(a["n"], 1)
            v = a[key] if key == "n" else (
                a["ln"] / n if key == "ln" else 100 * a[key] / n)
            cells.append(fmt.format(v))
        md.append(f"| {label} | " + " | ".join(cells) + " |")
    return md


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

    per = {c: {"n": 0, "ln": 0, "first": 0, "last": 0, "p0": 0, "o": 0, "q": 0, "dy": 0, "m": 0}
           for c in range(1, 9)}
    for r, toks in rows:
        for i, w in enumerate(toks):
            c = carrier.get(w, 0)
            if not 1 <= c <= 8:
                continue
            a = per[c]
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
          "## По числу разделов-носителей", "",
          ("| носителей | вхождений | длина | край строки | первое в абзаце | "
          "на o | на q | на dy | на m |"),
          "|---|---|---|---|---|---|---|---|---|"]
    for c in range(1, 9):
        a = per[c]
        n = max(a["n"], 1)
        100 * (a["first"] + a["last"] - (a["n"] if False else 0)) / n
        md.append(f"| {c} | {a['n']} | {a['ln']/n:.2f} | "
                  f"{100*(a['first']+a['last'])/n:.1f}% | "
                  f"{100*a['p0']/n:.1f}% | {100*a['o']/n:.1f}% | "
                  f"{100*a['q']/n:.1f}% | {100*a['dy']/n:.1f}% | "
                  f"{100*a['m']/n:.1f}% |")
    md += [""]
    md += table(profile(rows, carrier, 1, 8), "Строго: 1 раздел / 8")
    md += [""] + table(profile(rows, carrier, 2, 7), "Мягко: ≤2 / ≥7")
    md += [""] + table(profile(rows, carrier, 3, 6), "По 3 с каждой стороны")
    md += [""] + table(profile(rows, carrier, 4, 5), "4/8 без середины")
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
