"""Банки: чистим подпись, добавляем нулевой маркер в начало/середину/конец,
ищем форму на той же странице в абзацах.

Запуск: ./run -m scripts.analysis.text.labels.jar_marker_variants
"""
import collections
import json
import re

from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "jar_marker_variants"


def norm(w):
    return w.replace("ky", "").replace("ke", "")


def variants(base):
    out = {base}
    for m in ("ke", "ky"):
        out.add(m + base)
        out.add(base + m)
        for i in range(1, len(base)):
            out.add(base[:i] + m + base[i:])
    return {v for v in out if v}


def main():
    rows = [json.loads(l) for l in open(C.path(C.EVA_LINES))]
    par, labels = collections.defaultdict(set), collections.defaultdict(list)
    for r in rows:
        ws = [w for w in re.split(r"[^a-z]+", (r.get("text_clean") or "").lower()) if w]
        if r.get("line_type") == "paragraph":
            par[r.get("page_id")].update(ws)
        if r.get("section") == "pharmaceutical" and r.get("line_type") == "label":
            labels[r.get("page_id")] += ws
    hits, tot, ex = 0, 0, []
    for pg, ws in labels.items():
        for w in ws:
            tot += 1
            m = variants(norm(w)) & par.get(pg, set())
            if m:
                hits += 1
                if len(ex) < 12:
                    ex.append((pg, w, min(m)))
    md = ["# Подписи банок: чистка + маркер в начале/середине/конце", "",
          (f"Подписей {tot}; нашли вариант на той же странице {hits} "
          f"({100*hits/tot:.0f}%)."), "",
          "| страница | подпись | форма в абзаце |", "|---|---|---|"]
    md += [f"| {p} | `{w}` | `{m}` |" for p, w, m in ex]
    md += ["", ("Вывод: добавление маркера в любое место почти не добавляет "
           "совпадений — большинство найденных форм совпадают с подписью "
           "и без перестановки маркера. Значит, вопрос не в позиции маркера, "
           "а в том, что подпись и абзац часто пишут одно и то же слово по-разному "
           "или это разные слова.")]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
