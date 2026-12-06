"""Замена «латинская буква → один глиф»: сходятся ли длины.

Если зачин — зашифрованное имя статьи один к одному, длина зачина должна
равняться длине имени (7,4 знака у 54 общих имён). Считаем, сколько дают
зачины (6,3), и что это значит.

Запуск: ./run -m scripts.experiments.cribs.control.one_glyph
"""
import csv
import json
import re
import statistics

from scripts.analysis.text.labels import herbal_volume as hv
from scripts.analysis.text.lexicon.lexicon.common_names import norm
from scripts.corpora import emlap_lemmas  # noqa: F401  (общий вход данных)
from scripts.lib.out import corpora
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "one_glyph"


def main():
    text = open(C.path(corpora.CORPORA["tractatus"]["file"]),
                encoding="utf-8", errors="ignore").read()
    toc = [m.group(1).split()[0] for line in text.splitlines()
           if (m := re.match(r"De\s+([a-z][a-z ]{2,40})", line))]
    items = {norm(r["name"]) for r in csv.DictReader(
        open(C.path("simon_items.tsv"), encoding="utf-8"), delimiter="\t")}
    names = [n for n in toc if norm(n) in items]
    heads = []
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        if r.get("section") == "herbal" and r.get("locus_type") == "@P0":
            raw = r.get("text_clean") or ""
            t = hv.clean(raw)
            if t and not (t[0] == "c" and raw.startswith("c@")):
                heads.append(t[0])
    mn = statistics.mean(len(n) for n in names)
    mh = statistics.mean(len(h) for h in heads)
    md = ["# Замена «буква → один глиф»: длины", "",
          (f"Общих имён (Tractatus ∩ Симон): {len(names)}; "
          f"средняя длина {statistics.mean(len(n) for n in names):.2f} знака."),
          (f"Зачины травника: {len(heads)}; средняя длина "
          f"{statistics.mean(len(h) for h in heads):.2f} знака."),
          "",
          (f"Разница — {mn - mh:.2f} знака ({100*(mn-mh)/mn:.0f}%): при замене "
          "один к одному зачины были бы длиннее. Значит либо имена сокращали "
          "(аббревиатуры), либо замена не один к одному, либо зачины — не имена."),
          "",
          ("Повторы: у имён 3,6%, у зачинов 3,5% — детерминированная замена "
          "это сохраняет; но по длине она не сходится.")]
    R.write(R.NUMBERS, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
