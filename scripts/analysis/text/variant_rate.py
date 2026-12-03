"""Доля имён с «подвидами»: сколько основ имеют больше одной статьи.

Проверяем гипотезу «везде есть подвиды» числом: в Трактате, у 51 общего
с Симоном имени и в рукописи (зачины травника, подписи фармацевтики).

Запуск: ./run -m scripts.analysis.text.variant_rate
"""
import collections
import csv
import json
import re

from scripts.lib.out import corpora, corpus as C, results as R
from scripts.analysis.text import herbal_volume as hv
from scripts.analysis.text.common_names import norm

NAME = "variant_rate"


def main():
    text = open(C.path(corpora.CORPORA["tractatus"]["file"]),
                encoding="utf-8", errors="ignore").read()
    toc = [m.group(1) for line in text.splitlines()
           if (m := re.match(r"De\s+([a-z][a-z ]{2,40})", line))]
    by = collections.defaultdict(list)
    for name in toc:
        by[norm(name.split()[0])].append(name)
    items = []
    for line in open(C.path("simon_items.txt"), encoding="utf-8"):
        line = line.strip()
        if ":" in line:
            h, r = line.split(":", 1)
            items += [h.strip()] + [s.strip() for s in r.split(",") if len(s.strip()) > 2]
    si = {norm(w) for w in items}
    common = [k for k in by if k in si]
    heads = []
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        if r.get("section") == "herbal" and r.get("locus_type") == "@P0":
            raw = r.get("text_clean") or ""
            t = hv.clean(raw)
            if t and not (t[0] == "c" and raw.startswith("c@")):
                heads.append(t[0])
    ph = [w for r in map(json.loads, open(C.path(C.EVA_LINES)))
          if r.get("section") == "pharmaceutical" and r.get("line_type") == "label"
          for w in [hv.clean(r.get("text_clean") or "")]]
    ph = [t for t in ph if t]

    def rate(names):
        c = collections.Counter(names)
        return len([k for k, v in c.items() if v > 1]) / max(1, len(c))

    def topn(names):
        c = collections.Counter(names)
        return len([k for k, v in c.items() if v > 1])

    m_toc = len([k for k in by if len(by[k]) > 1])
    m_common = len([k for k in common if len(by[k]) > 1])
    pw = [w for t in ph for w in t]
    rows = [
        ("Tractatus (оглавление)", len(toc), len(by), m_toc,
         round(100 * m_toc / len(by), 1)),
        ("общие с Симоном", len(common), len(common), m_common,
         round(100 * m_common / len(common), 1)),
        ("травник (зачины)", len(heads), len(set(heads)), topn(heads),
         round(100 * rate(heads), 1)),
        ("фармацевтика (подписи)", len(pw), len(set(pw)), topn(pw),
         round(100 * rate(pw), 1)),
    ]
    md = ["# Доля имён с подвидами", "",
          "| список | статей | имён | с повтором | % |", "|---|---|---|---|---|"]
    md += [f"| {a} | {b} | {c} | {d} | {e} |" for a, b, c, d, e in rows]
    md += ["", "Доля имён, у которых больше одной статьи, около 5% везде: "
               "и в Трактате, и в рукописи. «Подвиды» в обоих случаях — это "
               "отдельные статьи с другим словом, а не приписанное уточнение."]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
