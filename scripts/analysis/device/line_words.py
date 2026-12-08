"""Слова в строке: распределение и меры по длине строки.

Строки — по разметке IVTFF (`line_type` = paragraph), слово — токен `text_clean`.
Короткие строки дают низкий стык просто из-за объёма, а не потому что они «другие».
"""

import json
import re
import statistics
from collections import defaultdict

from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpus, results, tables

ROWS = [("1–3", 1, 3), ("4–6", 4, 6), ("7–9", 7, 9), ("10+", 10, 99)]


def lines():
    for raw in open(corpus.path(corpus.EVA_LINES), encoding="utf-8"):
        rec = json.loads(raw)
        if rec["line_type"] != "paragraph":
            continue
        words = [w for w in re.split(r"[.,;?!]+", rec["text_clean"]) if w.strip()]
        if words:
            yield rec["section"], words


def main() -> None:
    data = list(lines())
    sizes = [len(w) for _, w in data]
    q = statistics.quantiles(sizes, n=4)
    out = [f"Строк: {len(data)}, слов: {sum(sizes)}, медиана {statistics.median(sizes):.0f} слов "
           f"на строку, квартили [{q[0]:.0f}, {q[1]:.0f}, {q[2]:.0f}].", ""]
    out.append("## Меры по длине строки")
    out.append("")
    rows, pres = [], []
    for name, lo, hi in ROWS:
        words = [w for _, ws in data if lo <= len(ws) <= hi for w in ws]
        if not words:
            continue
        m = M.metrics([T.to_glyphs(w) for w in words])
        n = sum(1 for _, ws in data if lo <= len(ws) <= hi)
        rows.append((name, m))
        pres.append((str(n), str(len(words))))
    out.append(tables.table(rows, "слов в строке", pre_head=("строк", "слов"), pres=pres))
    out.append("")
    out.append("## Слова в строке по разделам")
    out.append("")
    out.append("| раздел | строк | медиана | квартили 25–75 |")
    out.append("|---|---|---|---|")
    by = defaultdict(list)
    for sec, ws in data:
        by[sec].append(len(ws))
    for sec, v in sorted(by.items(), key=lambda kv: -len(kv[1])):
        if len(v) < 60:
            continue
        qq = statistics.quantiles(v, n=4)
        out.append(f"| {sec} | {len(v)} | {statistics.median(v):.0f} | {qq[0]:.0f}–{qq[2]:.0f} |")
    body = "\n".join(out)
    path = results.write(results.DEVICE, "line_words.md",
                         "# Слова в строке\n\nСтатус: наблюдение.\n\n" + body)
    print(body)
    print("запись:", path)


if __name__ == "__main__":
    main()
