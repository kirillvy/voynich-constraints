"""Общие названия: оглавление Tractatus против списка Симона.

Пересечение двух списков лекарственных названий — единственный оставшийся
источник пар «имя ↔ имя» для криба. Нормализация: нижний регистр, v→u,
j→i, снятие латинских окончаний; совпадением считается равная основа
или основа-префикс длиной ≥4.

Запуск: ./run -m scripts.analysis.text.lexicon.lexicon.common_names
"""
import csv
import re

from scripts.lib.out import corpora
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "common_names"
END = ("us", "um", "is", "es", "ae", "en", "o", "a", "i", "ix", "ex", "on", "os")


def norm(w):
    w = w.lower().replace("v", "u").replace("j", "i")
    w = re.sub(r"[^a-z]", "", w)
    for _ in range(2):
        for e in END:
            if len(w) - len(e) >= 3 and w.endswith(e):
                w = w[:-len(e)]
                break
    return w


def main():
    text = open(C.path(corpora.CORPORA["tractatus"]["file"]),
                encoding="utf-8", errors="ignore").read()
    toc = [m.group(1).split()[0] for line in text.splitlines()
           if (m := re.match(r"De\s+([a-z][a-z ]{2,40})", line))]
    sim = [r["name"] for r in csv.DictReader(
        open(C.path("simon_names.tsv"), encoding="utf-8"),
        delimiter="\t")]
    items = []
    for line in open(C.path("simon_items.txt"), encoding="utf-8"):
        line = line.strip()
        if ":" not in line:
            continue
        head, rest = line.split(":", 1)
        items.append(head.strip())
        items += [s.strip() for s in rest.split(",") if len(s.strip()) > 2]
    st = {}
    for w in toc:
        st.setdefault(norm(w), w)
    ss = {}
    for w in sim:
        ss.setdefault(norm(w), w)
    si = {}
    for w in items:
        si.setdefault(norm(w), w)
    exact_items = [(st[k], si[k]) for k in st if k in si]
    exact = [(st[k], ss[k]) for k in st if k in ss]
    near = []
    for k, w in st.items():
        if k in ss:
            continue
        for k2, w2 in ss.items():
            if len(k) >= 5 and len(k2) >= 5 and abs(len(k) - len(k2)) <= 2 and \
               (k.startswith(k2) or k2.startswith(k)):
                near.append((w, w2))
                break
    md = ["# Общие названия: Tractatus и Симон", "",
          (f"Оглавление Tractatus: {len(toc)} названий, {len(st)} основ; "
          f"список Симона: {len(sim)} названий, {len(ss)} основ; "
          f"с Симоном: точных общих основ: **{len(exact)}**, близких (префикс): {len(near)}; "
          f"с полным списком вещей (`simon_items.tsv`, {len(items)} названий, "
          f"{len(si)} основ): **{len(exact_items)}** общих."), "",
          "| Tractatus | Симон |", "|---|---|"]
    md += [f"| {a} | {b} |" for a, b in exact]
    md += ["", "Общие с полным списком вещей:", ""]
    md += [f"- {a} — {b}" for a, b in exact_items]
    md += ["", ("Общих названий мало — списки разных традиций; для криба этого "
               "мало, но это единственные пары, где мы знаем оба имени.")]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
